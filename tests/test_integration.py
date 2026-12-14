"""HA runtime tests using real HA fixtures and mocked camera/provider."""
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import pytest
from PIL import Image
from homeassistant import config_entries
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from custom_components.skycom_ai_vision.const import DOMAIN, DEFAULTS, EVENT
from custom_components.skycom_ai_vision.config_flow import form
from custom_components.skycom_ai_vision.providers.base import Reply

@pytest.fixture(autouse=True)
def auto_enable(enable_custom_integrations):
    yield

async def test_ui_schema(hass:HomeAssistant):
    result=await hass.config_entries.flow.async_init(DOMAIN,context={"source":config_entries.SOURCE_USER})
    assert result["step_id"]=="user"
    fields={str(k) for k in result["data_schema"].schema}
    assert {"camera","api_key","model","vehicle","person","animal","cloud_consent"}<=fields

async def test_runtime_analysis_and_unload(hass:HomeAssistant):
    entry=MockConfigEntry(domain=DOMAIN,title="Test AI",unique_id="camera.test",
        data={**DEFAULTS,"name":"Test AI","camera":"camera.test","api_key":"test-key","mode":"manual","frames":1,"cloud_consent":True,"keep_image":True})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    c=entry.runtime_data
    registry=er.async_get(hass)
    assert len(er.async_entries_for_config_entry(registry,entry.entry_id))>=35
    assert c.result is None
    b=BytesIO();Image.new("RGB",(64,64),"white").save(b,format="JPEG")
    data={"objects":{k:0 for k in c.cats},"description":"Test"}
    data["objects"]["garbage_truck"]=1
    events=[]
    unsub=hass.bus.async_listen(EVENT,lambda e:events.append(e.data))
    with patch("custom_components.skycom_ai_vision.coordinator.async_get_image",new=AsyncMock(return_value=SimpleNamespace(content=b.getvalue()))):
        c.provider.analyze=AsyncMock(return_value=Reply(data,(1000,100)))
        assert c.request("manual")
        assert not c.request("manual")
        await c.task
        await hass.async_block_till_done()
    assert c.result==data and c.status=="ready"
    assert c.ledger.data["calls"]==1 and c.ledger.data["cost"]==1200
    assert len(events)==1 and "garbage_truck" in events[0]["categories"]
    garbage=next(e for e in er.async_entries_for_config_entry(registry,entry.entry_id) if e.domain=="binary_sensor" and e.unique_id.endswith("_category_garbage_truck"))
    assert hass.states.get(garbage.entity_id).state=="on"
    c.invalidate()
    c.notify()
    assert hass.states.get(garbage.entity_id).state=="unknown"
    unsub()
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert c.closed
