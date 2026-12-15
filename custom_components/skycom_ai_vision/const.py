"""Constants for AI Vision."""
DOMAIN = "skycom_ai_vision"
PLATFORMS = ["sensor", "binary_sensor", "event", "image", "switch", "button", "number", "select"]
VERSION = "0.1.2"
DEFAULT_MODEL = "gpt-5.4-mini"
# Standard USD per million tokens; update rates when provider pricing changes.
RATES = {"gpt-5.4-mini": (0.75, 4.50), "gpt-5.4": (2.50, 15.00), "gpt-5.2": (1.75, 14.00)}
TRIGGERS = ("vehicle", "person", "animal", "motion")
DEFAULTS = {
    "model": DEFAULT_MODEL, "custom_model": "", "input_rate": 0.75, "output_rate": 4.5,
    "language": "sk", "mode": "event", "frames": 3, "frame_gap": 1.0,
    "cooldown": 15, "interval": 60, "ttl": 90, "daily_limit": 200,
    "monthly_budget": 10.0, "max_side": 1024, "deduplicate": True,
    "keep_image": False, "history": True, "enabled": True,
    "categories": "[]", "masks": "[]", "crop": "", "cloud_consent": False,
}
BUILTINS = {
    "vehicle": ("Vehicle", "Any road motor vehicle, including cars, motorcycles, vans, buses and trucks."),
    "car": ("Car", "Passenger car or SUV."),
    "person": ("Person", "Visible person; no identity or personal characteristics."),
    "motorcycle": ("Motorcycle", "Motorcycle or motor scooter."),
    "bicycle": ("Bicycle", "Bicycle."),
    "truck": ("Truck", "Truck, including specialized trucks."),
    "bus": ("Bus", "Bus or coach."),
    "garbage_truck": ("Garbage truck", "Refuse collection truck (garbage, rubbish, waste, sanitation, recycling). Look for a compactor or enclosed refuse body, loading hopper, bin-lift arms or rear/side collection equipment. Municipal waste markings (e.g. OLO) support identification when the body matches; color alone is insufficient. Includes rear, side and front loaders."),
    "ambulance": ("Ambulance", "Visibly identifiable ambulance, not a generic van."),
    "police": ("Police vehicle", "Visibly marked police vehicle only."),
    "fire_truck": ("Fire truck", "Visibly identifiable firefighting vehicle."),
    "delivery_vehicle": ("Delivery vehicle", "Visibly marked parcel or delivery vehicle; do not infer from a generic van."),
    "animal": ("Animal", "Visible animal."),
}
MAX_CUSTOM = 12
MAX_OUTPUT = 1800
EVENT = DOMAIN + "_detection"
