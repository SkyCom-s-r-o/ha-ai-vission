"""AI Vision by SkyCom."""
from homeassistant.helpers.storage import Store
from .const import DOMAIN, PLATFORMS

async def async_setup_entry(hass,entry):
    from .coordinator import VisionCoordinator
    coordinator=VisionCoordinator(hass,entry)
    await coordinator.load()
    entry.runtime_data=coordinator
    try:
        await hass.config_entries.async_forward_entry_setups(entry,PLATFORMS)
    except Exception:
        await coordinator.close()
        raise
    entry.async_on_unload(entry.add_update_listener(_reload))
    coordinator.start()
    return True

async def _reload(hass,entry):
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass,entry):
    result=await hass.config_entries.async_unload_platforms(entry,PLATFORMS)
    if result:
        await entry.runtime_data.close()
    return result

async def async_remove_entry(hass,entry):
    await Store(hass,1,f"{DOMAIN}.{entry.entry_id}").async_remove()
