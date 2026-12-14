"""Explicit allowlist; never export API keys, frames, prompts, entities or history."""
from .const import VERSION
async def async_get_config_entry_diagnostics(hass,entry):
    c=entry.runtime_data
    return {"version":VERSION,"model":c.config["model"],"mode":c.config["mode"],
            "frames":c.config["frames"],"status":c.status,"last_error":c.last_error,
            "calls_today":c.ledger.data["calls"],"monthly_estimate_usd":c.ledger.data["cost"]/1e6}
