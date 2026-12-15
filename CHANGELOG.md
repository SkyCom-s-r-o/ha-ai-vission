# Changelog

## 0.1.2

- Improve specialized refuse collection vehicle recognition with equipment and body-style cues, including OLO as supporting evidence.
- Explicitly request overlapping classifications and propagate validated positive child counts to parent categories without double-counting.
- Add regression tests for category overlap and generic truck false positives. No additional AI calls or default image-size changes.

## 0.1.1 (branding)

Add local Home Assistant brand icons at 256px and 512px.

## 0.1.0 — initial development version

- Config entries per camera, optional HA binary sensor triggers, interval and manual analysis.
- OpenAI Responses API, strict schema, built-in object categories and JSON-defined custom categories.
- Per-camera cost reservation, persistent daily and monthly counters, request cooldown and backoff.
- Binary/count/text/event/image/control entities; finite result validity.
- Image masking, cropping, compression, opt-in last image in RAM.
- Slovak and English translations, install instructions and example dashboard.
- CI tests and downloadable build artifact; no Marketplace submission or tagged release.
