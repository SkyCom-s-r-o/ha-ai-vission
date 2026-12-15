"""Pure configuration, response and budget logic (no Home Assistant dependency)."""
from __future__ import annotations
from datetime import datetime, timezone
from math import ceil, isfinite
import json
import re
from .const import BUILTINS, MAX_CUSTOM, MAX_OUTPUT, RATES

def categories(raw):
    value = json.loads(raw or "[]") if isinstance(raw, str) else raw
    if not isinstance(value, list) or len(value) > MAX_CUSTOM:
        raise ValueError("Invalid categories")
    out = {k: {"id": k, "name": n, "prompt": p, "type": "count"} for k, (n,p) in BUILTINS.items()}
    for item in value:
        if not isinstance(item, dict):
            raise ValueError("Invalid category")
        key, name, prompt, kind = (item.get(k) for k in ("id", "name", "prompt", "type"))
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}",key) or key in out:
            raise ValueError("Invalid or duplicate category ID")
        if not isinstance(name,str) or not 1 <= len(name.strip()) <= 60 or not isinstance(prompt,str) or not 1 <= len(prompt.strip()) <= 350 or kind not in ("binary","count","text","event"):
            raise ValueError("Invalid category fields")
        out[key] = {"id":key,"name":name.strip(),"prompt":prompt.strip(),"type":kind}
    return out

def rect(v):
    if not isinstance(v,list) or len(v)!=4 or any(type(x) not in (int,float) or not isfinite(x) or not 0<=x<=1 for x in v):
        raise ValueError("Invalid rectangle")
    if v[0]>=v[2] or v[1]>=v[3]:
        raise ValueError("Empty rectangle")
    return v

def regions(masks, crop):
    masks = json.loads(masks or "[]") if isinstance(masks,str) else masks
    if not isinstance(masks,list) or len(masks)>12:
        raise ValueError("Invalid masks")
    return [rect(v) for v in masks], rect(json.loads(crop) if isinstance(crop,str) else crop) if crop else None

def rates(config):
    model=config["model"]
    if model in RATES:
        return RATES[model]
    a,b=float(config["input_rate"]),float(config["output_rate"])
    if not all(isfinite(x) and 0 < x <= 1000 for x in (a,b)):
        raise ValueError("Invalid rates")
    return a,b

def schema(cats):
    fields = {}
    for key,c in cats.items():
        kind=c["type"]
        if kind=="count":
            fields[key]={"type":["integer","null"]}
        elif kind in ("binary","event"):
            fields[key]={"type":["boolean","null"]}
        else:
            fields[key]={"type":["string","null"]}
    return {"type":"object","properties":{
        "objects":{"type":"object","properties":fields,"required":list(fields),"additionalProperties":False},
        "description":{"type":"string"}
    },"required":["objects","description"],"additionalProperties":False}

def clean_text(s, limit):
    if not isinstance(s,str) or len(s)>limit:
        raise ValueError("Invalid text")
    return " ".join(s.split())

def validate_result(data,cats):
    if not isinstance(data,dict) or set(data)!={"objects","description"}:
        raise ValueError("Invalid response shape")
    objs=data["objects"]
    if not isinstance(objs,dict) or set(objs)!=set(cats):
        raise ValueError("Missing or unexpected categories")
    result={}
    for key,value in objs.items():
        kind=cats[key]["type"]
        if value is not None:
            if kind=="count" and (type(value) is not int or not 0<=value<=1000):
                raise ValueError("Invalid count")
            if kind in ("binary","event") and type(value) is not bool:
                raise ValueError("Invalid boolean")
            if kind=="text":
                value=clean_text(value,200)
        result[key]=value
    # Counts are maxima over frames, so only propagate safe lower bounds;
    # do not sum overlapping categories or counts from different frames.
    for child,parent in (("garbage_truck","truck"),("truck","vehicle"),
                         ("car","vehicle"),("motorcycle","vehicle"),
                         ("bus","vehicle"),("ambulance","vehicle"),
                         ("police","vehicle"),("fire_truck","vehicle"),
                         ("delivery_vehicle","vehicle")):
        count=result.get(child)
        if type(count) is int and count>0 and parent in result:
            current=result[parent]
            if current is None or (type(current) is int and current<count):
                result[parent]=count
    return {"objects":result,"description":clean_text(data["description"],600)}

def present(value):
    if value is None:
        return None
    if type(value) is bool:
        return value
    if type(value) is int:
        return value>0
    return None

def periods(now=None):
    now=now or datetime.now(timezone.utc)
    return now.date().isoformat(),now.strftime("%Y-%m")

def price(input_tokens, output_tokens, rate):
    if any(type(x) is not int or x<0 for x in (input_tokens,output_tokens)):
        raise ValueError("Invalid usage")
    return ceil(input_tokens*rate[0]+output_tokens*rate[1]) # micro USD

def reservation(config):
    # Conservative local estimate, not a provider-guaranteed bound.
    return price(8192 + 8192*int(config["frames"]), MAX_OUTPUT, rates(config))

class Ledger:
    def __init__(self, saved=None):
        self.data={"day":"","month":"","calls":0,"cost":0,"uncertain":0,"lifetime_calls":0,"history":[]}
        if isinstance(saved,dict):
            self.data.update(saved)
        self.roll()
    def roll(self,now=None):
        day,month=periods(now)
        if self.data["day"]!=day:
            self.data.update(day=day,calls=0)
        if self.data["month"]!=month:
            self.data.update(month=month,cost=0,uncertain=0)
    def reserve(self,config,now=None):
        self.roll(now)
        amount=reservation(config)
        if self.data["calls"]>=config["daily_limit"]:
            return None,"daily_limit"
        if self.data["cost"]+amount>int(config["monthly_budget"]*1_000_000):
            return None,"monthly_limit"
        self.data["calls"]+=1
        self.data["lifetime_calls"]+=1
        self.data["cost"]+=amount
        self.data["uncertain"]+=amount
        return (self.data["month"],amount),None
    def settle(self,ticket,usage,rate):
        # If no reliable usage, leave reserved cost in the uncertain subtotal.
        if usage is None:
            return
        month,amount=ticket
        actual=price(usage[0],usage[1],rate)
        if month==self.data["month"]:
            self.data["cost"]+=actual-amount
            self.data["uncertain"]-=amount
    def record(self,item):
        self.data["history"]=(self.data["history"]+[item])[-100:]
