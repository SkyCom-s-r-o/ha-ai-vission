"""UI setup and options; never send images as part of configuration."""
import re
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector, entity_registry as er
from .const import DOMAIN, DEFAULTS, RATES, TRIGGERS
from .core import categories, regions, rates

def settings(entry):
    return {**DEFAULTS,**entry.data,**entry.options}

def form(current, initial):
    def req(k, s):
        return vol.Required(k,default=current.get(k,DEFAULTS.get(k)) ),s
    def select(options, custom=False):
        return selector.SelectSelector(selector.SelectSelectorConfig(options=options,mode=selector.SelectSelectorMode.DROPDOWN,custom_value=custom))
    def number(low,high,step=1):
        return selector.NumberSelector(selector.NumberSelectorConfig(min=low,max=high,step=step,mode=selector.NumberSelectorMode.BOX))
    text=selector.TextSelector()
    multiline=selector.TextSelector(selector.TextSelectorConfig(multiline=True))
    password=selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))
    fields={}
    if initial:
        fields[vol.Required("name",default="AI Vision")]=text
        fields[vol.Required("camera")]=selector.EntitySelector(selector.EntitySelectorConfig(domain="camera"))
        fields[vol.Required("api_key")]=password
    else:
        fields[vol.Optional("api_key")]=password
    for t in TRIGGERS:
        fields[vol.Optional(t,default=current.get(t,[]))]=selector.EntitySelector(selector.EntitySelectorConfig(domain="binary_sensor",multiple=True))
    options=list(RATES)
    if current.get("model") not in options:
        options.append(current["model"])
    for k,s in [
        ("model",select(options,True)),("input_rate",number(.001,1000,.001)),("output_rate",number(.001,1000,.001)),
        ("language",select(["sk","en","cs"])),("mode",select(["event","interval","manual","hybrid"])),
        ("frames",number(1,5)),("frame_gap",number(.5,5,.5)),("cooldown",number(5,600)),
        ("interval",number(15,3600)),("ttl",number(15,3600)),("daily_limit",number(1,10000)),
        ("monthly_budget",number(.1,10000,.1)),("max_side",number(320,1600,32)),
        ("deduplicate",selector.BooleanSelector()),("keep_image",selector.BooleanSelector()),
        ("history",selector.BooleanSelector()),("enabled",selector.BooleanSelector()),
        ("categories",multiline),("masks",multiline),("cloud_consent",selector.BooleanSelector())
    ]:
        key,value=req(k,s);fields[key]=value
    fields[vol.Optional('crop',default=current.get('crop',''))]=text
    return vol.Schema(fields)

def check(hass, config):
    if not config.get("cloud_consent"):
        return "consent"
    if not isinstance(config.get("api_key"),str) or not config["api_key"].strip():
        return "api_key"
    if not isinstance(config.get("name"),str) or not config["name"].strip():
        return "invalid_config"
    if not re.fullmatch(r"[a-zA-Z0-9._:-]{1,120}",config["model"]):
        return "invalid_model"
    if config["mode"]=="event" and not any(config.get(t) for t in TRIGGERS):
        return "no_triggers"
    registry=er.async_get(hass)
    for t in TRIGGERS:
        for eid in config.get(t,[]):
            entity=registry.async_get(eid)
            if entity and entity.platform==DOMAIN:
                return "recursive_trigger"
    try:
        categories(config["categories"])
        regions(config["masks"],config["crop"])
        rates(config)
    except (ValueError,TypeError,KeyError):
        return "invalid_config"
    return None

def normalize(config):
    for k in ("frames","cooldown","interval","ttl","daily_limit","max_side"):
        config[k]=int(config[k])
    config["api_key"]=config["api_key"].strip()
    config["name"]=config["name"].strip()[:80]
    return config

class VisionConfigFlow(config_entries.ConfigFlow,domain=DOMAIN):
    VERSION=1
    async def async_step_user(self,user_input=None):
        errors={}
        defaults=DEFAULTS.copy()
        if user_input is not None:
            data={**DEFAULTS,**user_input}
            error=check(self.hass,data)
            if not error:
                await self.async_set_unique_id(data["camera"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=data["name"],data=normalize(data))
            errors["base"]=error
            defaults.update({k:v for k,v in user_input.items() if k!="api_key"})
        return self.async_show_form(step_id="user",data_schema=form(defaults,True),errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return VisionOptions()

class VisionOptions(config_entries.OptionsFlow):
    async def async_step_init(self,user_input=None):
        current=settings(self.config_entry)
        errors={}
        if user_input is not None:
            data={**current,**{k:v for k,v in user_input.items() if k!="api_key" or (isinstance(v,str) and v.strip())}}
            error=check(self.hass,data)
            if not error:
                data=normalize(data)
                options={k:v for k,v in data.items() if k not in ("name","camera")}
                return self.async_create_entry(title="",data=options)
            errors["base"]=error
            current=data
        return self.async_show_form(step_id="init",data_schema=form(current,False),errors=errors)
