from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from .entity import VisionEntity
async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([Analyze(entry.runtime_data)])
class Analyze(VisionEntity,ButtonEntity):
    def __init__(self,c):
        super().__init__(c,"analyze_now")
    async def async_press(self):
        if not self.coord.request("manual"):
            raise HomeAssistantError("Analysis not scheduled: disabled, busy, cooldown or API backoff.")
