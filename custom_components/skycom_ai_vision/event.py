from homeassistant.components.event import EventEntity
from homeassistant.core import callback
from .entity import VisionEntity

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([VisionEvent(entry.runtime_data)])

class VisionEvent(VisionEntity,EventEntity):
    _attr_event_types=["detection"]
    def __init__(self,c):
        super().__init__(c,"detection")
        self.sequence=0
    @callback
    def _changed(self):
        if self.coord.event_sequence!=self.sequence:
            self.sequence=self.coord.event_sequence
            self._trigger_event("detection",self.coord.event_data)
            self.async_write_ha_state()
