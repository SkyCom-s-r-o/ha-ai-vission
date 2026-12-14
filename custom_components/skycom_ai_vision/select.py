from homeassistant.components.select import SelectEntity
from .entity import VisionEntity
from .const import RATES
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Model(entry.runtime_data)])
class Model(VisionEntity,SelectEntity):
    def __init__(self,c):
        super().__init__(c,"model")
        self._attr_options=list(dict.fromkeys([*RATES,c.config["model"]]))
    @property
    def current_option(self):
        return self.coord.config["model"]
    async def async_select_option(self,option):
        self.coord.change("model",option)
