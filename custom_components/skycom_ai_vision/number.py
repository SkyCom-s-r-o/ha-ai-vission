from homeassistant.components.number import NumberEntity, NumberMode
from .entity import VisionEntity
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Cooldown(entry.runtime_data)])
class Cooldown(VisionEntity,NumberEntity):
    _attr_native_min_value=5
    _attr_native_max_value=600
    _attr_native_step=1
    _attr_native_unit_of_measurement="s"
    _attr_mode=NumberMode.BOX
    def __init__(self,c):
        super().__init__(c,"cooldown")
    @property
    def native_value(self):
        return self.coord.config["cooldown"]
    async def async_set_native_value(self,value):
        self.coord.change("cooldown",int(value))
