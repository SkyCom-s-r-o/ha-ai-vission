# AI Vision by SkyCom

![AI Vision by SkyCom](docs/logo.svg)

**See beyond motion.** Universal, event-driven camera scene classification for Home Assistant.

Free MIT-licensed integration. You bring your own OpenAI API key and pay OpenAI directly. No SkyCom backend, registration, subscription, Frigate or MQTT required. This is a custom integration, not an HA OS add-on. Version 0.1.0 is a development build, not a safety system or an officially listed Marketplace integration.

[Slovenský návod](docs/sk.md) · [Configuration](docs/configuration.md) · [Privacy and costs](docs/privacy.md) · [Dashboard](examples/dashboard.yaml)

## What it does

- Accepts any existing camera entity that provides snapshots through HA.
- Optional person, vehicle, animal and motion binary sensor inputs; event, interval, hybrid or manual mode.
- Captures 1–5 successive images, masks/crops them locally and submits them in one OpenAI Responses request. No continuous cloud video upload.
- Built-in categories: vehicle, car, person, motorcycle, bicycle, truck, bus, garbage truck, ambulance, marked police vehicle, fire truck, marked delivery vehicle and animal.
- Custom categories with binary, count, text or event output, configured through the UI as JSON.
- Per-camera device and entities, live HA state updates after each completed analysis, expiring results and positive detection events.
- Persistent UTC daily request count and monthly estimated cost, pre-request reservation, cooldown, exact-image deduplication, and API error backoff.
- Local metadata history (100 analyses; last 10 exposed in an entity); last masked image in RAM only when enabled.
- SK/EN interface; SK/EN/CS scene descriptions. Model selection and custom model pricing.
- No person identification, plate reading, face recognition, owner lookup or tracking.

## Installation

**Target Home Assistant 2026.3 or later.** Compatibility with a particular camera and HA build must be verified. Create a backup before installing custom integrations.

### HACS / compatible Marketplace custom repository

Add **https://github.com/SkyCom-s-r-o/ha-ai-vission** as a custom repository, category **Integration**. Install the integration if your repository manager offers the main/default branch. Restart Home Assistant. No official listing or tagged release has been created; if a manager requires a release, use manual installation below.

### Manual / ZIP

Download the latest successful CI artifact at [Actions](https://github.com/SkyCom-s-r-o/ha-ai-vission/actions/workflows/ci.yml), or download the repository source archive. Extract the artifact and, if needed, the inner ZIP. Copy the entire folder **custom_components/skycom_ai_vision/** into HA's configuration directory so that **/config/custom_components/skycom_ai_vision/manifest.json** exists. Restart HA. Do not copy the repository root as the integration folder.

### Setup

1. Settings → Devices & services → Add integration → **AI Vision by SkyCom**.
2. Name the device, choose a working camera entity, and enter an OpenAI project API key. Create one at https://platform.openai.com/api-keys; activate API billing separately.
3. For the first test choose **manual**, one frame, GPT-5.4 mini, and a 5 USD monthly budget. Select the appropriate privacy masks/crop and authorize cloud image processing only if permitted.
4. Save, open the new device and press **Analyze now**. Check status, description, object counts and cost sensors. The key and image capability are tested by this paid request, not during setup.
5. For automatic operation open Configure and select event/hybrid mode plus the camera's detection sensors. Add another config entry for each additional camera.

Example for Reolink: select its clear camera stream for snapshots and vehicle/person/pet binary sensors as triggers. Actual entity IDs depend on your HA instance. Reolink detection is only a trigger; AI independently classifies the captured scene.

## Data flow

Camera / detection entities → single per-camera analysis task → masked JPEG snapshots → OpenAI structured JSON → validation → sensors / events / local history.

Only off→on binary transitions trigger analysis. Events while busy or inside cooldown are dropped (not queued). Interval and hybrid modes can be used without detector inputs. The integration does not subscribe to RTSP directly, distinguish new cars from parked ones, or guarantee that garbage collection occurred. Counts are approximate maximum simultaneous visible counts across sampled frames, not counts of unique vehicles over time. Zero/false is a model assertion of absence; null is unknown. All current category states become unknown after the TTL or a failed analysis. An event fires when one or more categories become newly positive relative to the preceding valid result. Expiry resets that baseline.

## Documentation

- [Configuration reference and custom category examples](docs/configuration.md)
- [Privacy, retention, cost and security](docs/privacy.md)
- [Slovenská dokumentácia](docs/sk.md)
- [Example Lovelace view](examples/dashboard.yaml)
- [Example automation](examples/automations.yaml)

## Development

Python, Home Assistant config entries and entity platforms, aiohttp supplied by HA and Pillow declared as an integration requirement. No external API SDK dependencies. See .github/workflows/ci.yml for the pinned test environment. Tests use synthetic data and mocked API responses; no key is required and no camera image is sent to OpenAI in CI.

References: [HA config flows](https://developers.home-assistant.io/docs/core/integration/config_flow/), [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/), [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [pricing](https://developers.openai.com/api/docs/pricing). See LICENSE. The software license does not include free OpenAI usage.

This initial implementation has not been installed on a real HA system or tested against a real Reolink camera/API key during development. Verify before relying on notifications. Never use as an emergency dispatch or security-critical decision system.
