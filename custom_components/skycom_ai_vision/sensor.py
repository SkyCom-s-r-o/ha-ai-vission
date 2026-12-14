"""Counts, text, history and cost telemetry."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from .entity import VisionEntity
from .const import BUILTINS

METRICS=("description","last_analysis","status","api_calls_today","monthly_cost","uncertain_cost","latency","last_trigger","last_error","history")
async def async_setup_entry(hass,entry,async_add_entities):
    c=entry.runtime_data
    async_add_entities([Metric(c,k) for k in METRICS]+[CategoryValue(c,k,v) for k,v in c.cats.items() if v["type"] in ("count","text")])

class Metric(VisionEntity,SensorEntity):
    def __init__(self,c,k):
        super().__init__(c,k)
        if k=="last_analysis":
            self._attr_device_class=SensorDeviceClass.TIMESTAMP
        if k in ("monthly_cost","uncertain_cost"):
            self._attr_native_unit_of_measurement="USD"
            self._attr_suggested_display_precision=4
        if k=="latency":
            self._attr_native_unit_of_measurement="ms"
        if k=="api_calls_today":
            self._attr_state_class=SensorStateClass.TOTAL_INCREASING

    @property
    def native_value(self):
        c=self.coord
        values={"description":c.result["description"][:255] if c.result else None,
            "last_analysis":c.last_analysis,"status":c.status,"api_calls_today":c.ledger.data["calls"],
            "monthly_cost":round(c.ledger.data["cost"]/1e6,6),"uncertain_cost":round(c.ledger.data["uncertain"]/1e6,6),
            "latency":c.latency,"last_trigger":c.last_trigger,"last_error":c.last_error,"history":len(c.ledger.data["history"])}
        return values[self.key]
    @property
    def extra_state_attributes(self):
        if self.key=="history":
            return {"recent":self.coord.ledger.data["history"][-10:]}
        if self.key=="description" and self.coord.result:
            return {"full_description":self.coord.result["description"]}
        return None

class CategoryValue(VisionEntity,SensorEntity):
    def __init__(self,c,k,v):
        super().__init__(c,k+"_count" if v["type"]=="count" else k,None if k in BUILTINS else v["name"]+(" count" if v["type"]=="count" else ""))
        self._attr_unique_id=f'{c.entry.entry_id}_category_{v["type"]}_{k}'
        self.category=k
        if v["type"]=="count":
            self._attr_state_class=SensorStateClass.MEASUREMENT
    @property
    def native_value(self):
        return self.coord.result["objects"][self.category] if self.coord.result else None
