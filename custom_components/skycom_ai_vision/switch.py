from homeassistant.components.switch import SwitchEntity
from .entity import VisionEntity
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Enabled(entry.runtime_data)])
class Enabled(VisionEntity,SwitchEntity):
    def __init__(self,c):
        super().__init__(c,"enabled")
    @property
    def is_on(self):
        return self.coord.config["enabled"]
    async def async_turn_on(self,**kwargs):
        self.coord.change("enabled",True)
    async def async_turn_off(self,**kwargs):
        self.coord.config["enabled"]=False
        self.coord.change("enabled",False)
