"""Tri-state category sensors."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from .entity import VisionEntity
from .const import BUILTINS
from .core import present

async def async_setup_entry(hass,entry,async_add_entities):
    c=entry.runtime_data
    async_add_entities([Detection(c,k,v) for k,v in c.cats.items() if v["type"] in ("count","binary","event")])

class Detection(VisionEntity,BinarySensorEntity):
    _attr_icon="mdi:eye"
    def __init__(self,c,k,v):
        super().__init__(c,k,None if k in BUILTINS else v["name"])
        self._attr_unique_id=f"{c.entry.entry_id}_category_{k}"
    @property
    def is_on(self):
        if self.coord.result is None:
            return None
        return present(self.coord.result["objects"][self.key])
