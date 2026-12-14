"""Shared push entities."""
from homeassistant.helpers.entity import Entity, DeviceInfo
from homeassistant.core import callback
from .const import DOMAIN, VERSION

class VisionEntity(Entity):
    _attr_should_poll=False
    _attr_has_entity_name=True
    def __init__(self,coord,key,name=None):
        self.coord=coord
        self.key=key
        self._attr_unique_id=f"{coord.entry.entry_id}_{key}"
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,coord.entry.entry_id)},name=coord.config["name"],manufacturer="SkyCom",model="AI Vision",sw_version=VERSION)
        if name is None:
            self._attr_translation_key=key
        else:
            self._attr_name=name

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.coord.add_listener(self._changed))

    @callback
    def _changed(self):
        self.async_write_ha_state()
