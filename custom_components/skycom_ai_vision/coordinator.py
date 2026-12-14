"""Per-camera event scheduler, persistent budget and expiring result state."""
from __future__ import annotations
import asyncio
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import time
from homeassistant.components.camera import async_get_image
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval, async_call_later
from homeassistant.helpers.storage import Store
from .const import DOMAIN, TRIGGERS, EVENT
from .config_flow import settings
from .core import Ledger, categories, regions, rates, present
from .camera_processor import process_image
from .providers.openai import OpenAIProvider

class VisionCoordinator:
    def __init__(self,hass,entry):
        self.hass=hass
        self.entry=entry
        self.config=settings(entry)
        self.cats=categories(self.config["categories"])
        self.masks,self.crop=regions(self.config["masks"],self.config["crop"])
        self.provider=OpenAIProvider(async_get_clientsession(hass),self.config["api_key"])
        self.store=Store(hass,1,f"{DOMAIN}.{entry.entry_id}")
        self.ledger=Ledger()
        self.listeners=set()
        self.unsubs=[]
        self.task=None
        self.expiry=None
        self.closed=False
        self.result=None
        self.last_analysis=None
        self.last_image=None
        self.image_time=None
        self.latency=None
        self.last_trigger=None
        self.last_error=None
        self.status="idle" if self.config["enabled"] else "disabled"
        self.last_started=-1e9
        self.backoff_until=0
        self.last_hash=None
        self.last_success=0
        self.event_sequence=0
        self.event_data=None
        self.last_positive=set()

    async def load(self):
        self.ledger=Ledger(await self.store.async_load())
        if not self.config["history"]:
            self.ledger.data["history"]=[]
            await self.store.async_save(self.ledger.data)

    @callback
    def start(self):
        trigger_ids=list({eid for t in TRIGGERS for eid in self.config.get(t,[])})
        if trigger_ids and self.config["mode"] in ("event","hybrid"):
            self.unsubs.append(async_track_state_change_event(self.hass,trigger_ids,self._trigger))
        if self.config["mode"] in ("interval","hybrid"):
            self.unsubs.append(async_track_time_interval(self.hass,self._interval,timedelta(seconds=self.config["interval"])))
        self.unsubs.append(async_track_time_interval(self.hass,self._tick,timedelta(minutes=1)))

    @callback
    def add_listener(self,fn):
        self.listeners.add(fn)
        return lambda:self.listeners.discard(fn)

    @callback
    def notify(self):
        for fn in tuple(self.listeners):
            fn()

    @callback
    def _trigger(self,event):
        old=event.data.get("old_state")
        new=event.data.get("new_state")
        if new is not None and new.state=="on" and old is not None and old.state=="off":
            self.request("trigger")

    @callback
    def _interval(self,_):
        self.request("interval")

    @callback
    def _tick(self,_):
        if self.task is None or self.task.done():
            self.ledger.roll()
        self.notify()

    @callback
    def request(self,reason="manual"):
        if self.closed or not self.config["enabled"] or not self.config["cloud_consent"]:
            return False
        if self.task is not None and not self.task.done():
            return False
        now=time.monotonic()
        if now<self.backoff_until or now-self.last_started<self.config["cooldown"]:
            return False
        self.last_started=now
        self.task=self.hass.async_create_task(self._run(reason),f"{DOMAIN} {self.entry.entry_id}")
        return True

    @callback
    def invalidate(self):
        if self.expiry:
            self.expiry()
            self.expiry=None
        self.result=None
        self.last_positive.clear()

    @callback
    def _expire(self,_):
        self.expiry=None
        self.result=None
        self.last_positive.clear()
        if self.status=="ready":
            self.status="expired"
        self.notify()

    async def _run(self,reason):
        start=time.monotonic()
        self.last_trigger=reason
        self.status="capturing"
        self.last_error=None
        self.notify()
        try:
            self.ledger.roll()
            # Check limits before grabbing frames, reserve only before the paid request.
            from .core import reservation
            if self.ledger.data["calls"]>=self.config["daily_limit"]:
                self.status="daily_limit";self.invalidate();return
            if self.ledger.data["cost"]+reservation(self.config)>int(self.config["monthly_budget"]*1_000_000):
                self.status="monthly_limit";self.invalidate();return
            images=[]
            for i in range(self.config["frames"]):
                if i:
                    await asyncio.sleep(self.config["frame_gap"])
                img=await async_get_image(self.hass,self.config["camera"],timeout=10)
                images.append(await self.hass.async_add_executor_job(process_image,img.content,self.masks,self.crop,self.config["max_side"]))
            if self.closed or not self.config["enabled"]:
                return
            digest=sha256(b"".join(sha256(im).digest() for im in images)).digest()
            if reason!="manual" and self.config["deduplicate"] and digest==self.last_hash and self.result is not None and time.monotonic()-self.last_success<min(self.config["ttl"],120):
                self.status="ready"
                return
            ticket,error=self.ledger.reserve(self.config)
            if error:
                self.status=error;self.invalidate();return
            # Persist reservation before the first network byte. An interrupted or uncertain request remains charged to the local budget.
            await self.store.async_save(self.ledger.data)
            if self.closed or not self.config["enabled"]:
                return
            self.status="analyzing"
            self.notify()
            api_start=time.monotonic()
            reply=await self.provider.analyze(images,self.cats,self.config)
            self.latency=round((time.monotonic()-api_start)*1000)
            self.ledger.settle(ticket,reply.usage,rates(self.config))
            await self.store.async_save(self.ledger.data)
            if reply.error or reply.data is None:
                self.last_error=reply.error or "invalid_response"
                self.status="error"
                self.invalidate()
                if self.last_error=="rate_limit":
                    self.backoff_until=time.monotonic()+120
                elif self.last_error in ("authentication","permission"):
                    self.backoff_until=time.monotonic()+300
                return
            previous=self.last_positive.copy()
            self.invalidate()
            now=datetime.now(timezone.utc)
            self.last_analysis=now
            self.result=reply.data
            self.last_hash=digest
            self.last_success=time.monotonic()
            self.last_positive={k for k,v in self.result["objects"].items() if present(v) is True}
            if self.config["keep_image"]:
                self.last_image=images[-1]
                self.image_time=now
            self.status="ready"
            self.expiry=async_call_later(self.hass,self.config["ttl"],self._expire)
            # Publish events for newly observed positive categories; retain all successful analyses in optional metadata history.
            fresh=sorted(self.last_positive-previous)
            item={"timestamp":now.isoformat(),"objects":self.result["objects"],"description":self.result["description"],"trigger":reason}
            if self.config["history"]:
                self.ledger.record(item)
                await self.store.async_save(self.ledger.data)
            if fresh:
                self.event_sequence+=1
                self.event_data={"entry_id":self.entry.entry_id,"camera":self.config["camera"],"categories":fresh,**item}
                self.hass.bus.async_fire(EVENT,self.event_data)
        except asyncio.CancelledError:
            raise
        except Exception:
            # Do not log raw exceptions that may include camera credentials, images or keys.
            self.last_error="capture_or_storage_error" if self.status=="capturing" else "analysis_or_storage_error"
            self.status="error"
            self.invalidate()
        finally:
            self.notify()

    async def close(self):
        self.closed=True
        for unsub in self.unsubs:
            unsub()
        self.unsubs.clear()
        self.invalidate()
        if self.task and not self.task.done():
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        self.last_image=None
        self.listeners.clear()

    @callback
    def change(self,key,value):
        self.hass.config_entries.async_update_entry(self.entry,options={**self.entry.options,key:value})
