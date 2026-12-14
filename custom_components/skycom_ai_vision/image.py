from homeassistant.components.image import ImageEntity
from .entity import VisionEntity

async def async_setup_entry(hass,entry,async_add_entities):
    if entry.runtime_data.config["keep_image"]:
        async_add_entities([VisionImage(hass,entry.runtime_data)])

class VisionImage(VisionEntity,ImageEntity):
    _attr_content_type="image/jpeg"
    def __init__(self,hass,c):
        ImageEntity.__init__(self,hass)
        VisionEntity.__init__(self,c,"last_detection")
    @property
    def image_last_updated(self):
        return self.coord.image_time
    @property
    def available(self):
        return self.coord.last_image is not None
    async def async_image(self):
        return self.coord.last_image
