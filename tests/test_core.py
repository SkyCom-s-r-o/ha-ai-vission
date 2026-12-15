from datetime import datetime, timezone, timedelta
from io import BytesIO
import json
import pytest
from PIL import Image
from custom_components.skycom_ai_vision.const import DEFAULTS, BUILTINS
from custom_components.skycom_ai_vision.core import categories, regions, schema, validate_result, present, Ledger, reservation, price, rates
from custom_components.skycom_ai_vision.camera_processor import process_image
from custom_components.skycom_ai_vision.providers.openai import payload, decode

def result(cats):
    return {"objects":{key:None for key in cats},"description":"Test scene"}

def test_custom_and_strict_response():
    cats=categories('[{"id":"gate","name":"Gate","prompt":"Visible gate open?","type":"binary"},{"id":"condition","name":"Condition","prompt":"Describe visible condition","type":"text"}]')
    assert len(cats)==len(BUILTINS)+2
    data=result(cats)
    data["objects"].update(car=3,gate=True,condition=" Clear  view ")
    parsed=validate_result(data,cats)
    assert parsed["objects"]["condition"]=="Clear view"
    assert present(parsed["objects"]["car"]) is True
    assert present(None) is None and present(0) is False
    assert schema(cats)["properties"]["objects"]["additionalProperties"] is False
    for invalid in [True,-1,1001,"3",3.1]:
        data["objects"]["car"]=invalid
        with pytest.raises(ValueError):
            validate_result(data,cats)
    data["objects"].pop("gate")
    with pytest.raises(ValueError):
        validate_result(data,cats)
    with pytest.raises(ValueError):
        categories('[{"id":"car","name":"x","prompt":"x","type":"count"}]')

def test_masks_crop_resize():
    masks,crop=regions("[[0,0,0.5,1]]","[0,0,1,1]")
    b=BytesIO();Image.new("RGB",(200,100),"white").save(b,format="PNG")
    out=Image.open(BytesIO(process_image(b.getvalue(),masks,crop,100)))
    assert out.size==(100,50)
    assert max(out.getpixel((10,20)))<15
    assert min(out.getpixel((90,20)))>240
    for bad in ["[[0,0,0,1]]","[[0,0,2,1]]","[[0,0,NaN,1]]","[[true,0,1,1]]"]:
        with pytest.raises(ValueError):
            regions(bad,"")

def test_budget_reserved_before_request_and_settled():
    now=datetime(2026,12,14,tzinfo=timezone.utc)
    cfg={**DEFAULTS,"daily_limit":2,"monthly_budget":1}
    ledger=Ledger();ticket,err=ledger.reserve(cfg,now)
    assert err is None and ledger.data["cost"]==reservation(cfg)
    ledger.settle(ticket,(1000,100),rates(cfg))
    assert ledger.data["cost"]==1200 and ledger.data["uncertain"]==0
    second,err=ledger.reserve(cfg,now);assert second and not err
    ledger.settle(second,None,rates(cfg))
    assert ledger.data["uncertain"]==second[1]
    assert ledger.reserve(cfg,now)[1]=="daily_limit"
    loaded=Ledger(dict(ledger.data))
    # Constructor rolls according to wall clock; for deterministic testing, restore the historical fixture.
    loaded.data.update(ledger.data)
    loaded.roll(now+timedelta(days=1));assert loaded.data["calls"]==0
    assert loaded.data["cost"]==ledger.data["cost"]
    loaded.roll(datetime(2027,1,1,tzinfo=timezone.utc))
    assert loaded.data["cost"]==0 and loaded.data["uncertain"]==0
    assert loaded.data["lifetime_calls"]==2
    assert loaded.reserve({**cfg,"monthly_budget":0.001},datetime(2027,1,1,tzinfo=timezone.utc))[1]=="monthly_limit"

def test_response_api_contract_and_refusal():
    cats=categories("[]")
    req=payload([b"abc"],cats,DEFAULTS)
    assert req["store"] is False and req["text"]["format"]["strict"] is True
    assert req["input"][0]["content"][1]["image_url"]=="data:image/jpeg;base64,YWJj"
    assert req["reasoning"]["effort"]=="none"
    body={"status":"completed","usage":{"input_tokens":100,"output_tokens":30},
          "output":[{"type":"message","content":[{"type":"output_text","text":json.dumps(result(cats))}]}]}
    reply=decode(body,cats)
    assert reply.error is None and reply.usage==(100,30)
    body["output"][0]["content"]=[{"type":"refusal","refusal":"No"}]
    reply=decode(body,cats)
    assert reply.error=="refusal" and reply.usage==(100,30)
    body["status"]="incomplete"
    assert decode(body,cats).error=="incomplete_response"

def test_history_bound():
    l=Ledger()
    for i in range(120):
        l.record({"n":i})
    assert len(l.data["history"])==100 and l.data["history"][0]["n"]==20


@pytest.mark.parametrize("truck,vehicle,expected_truck,expected_vehicle", [
    (0,0,1,1), (None,None,1,1), (2,8,2,8), (0,5,1,5),
])
def test_garbage_truck_hierarchy(truck,vehicle,expected_truck,expected_vehicle):
    cats=categories("[]")
    data=result(cats)
    data["objects"].update(garbage_truck=1,truck=truck,vehicle=vehicle)
    parsed=validate_result(data,cats)["objects"]
    assert parsed["garbage_truck"]==1
    assert parsed["truck"]==expected_truck
    assert parsed["vehicle"]==expected_vehicle


def test_generic_truck_is_not_assumed_to_be_garbage_truck():
    cats=categories("[]")
    data=result(cats)
    data["objects"].update(truck=1,garbage_truck=0)
    parsed=validate_result(data,cats)["objects"]
    assert parsed["truck"]==1 and parsed["vehicle"]==1
    assert parsed["garbage_truck"]==0
    data["objects"]["garbage_truck"]=None
    assert validate_result(data,cats)["objects"]["garbage_truck"] is None


def test_prompt_specialized_vehicle_overlap():
    cats=categories("[]")
    req=payload([b"abc"],cats,DEFAULTS)
    prompt=req["input"][0]["content"][0]["text"]
    assert "not mutually exclusive" in prompt
    assert "garbage_truck, truck and vehicle" in prompt
    assert "bin-lift" in prompt
    assert "color alone is insufficient" in prompt
