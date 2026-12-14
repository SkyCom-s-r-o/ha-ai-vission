# Configuration reference

One config entry corresponds to one camera. Camera and name are chosen at creation; remove and recreate the entry to change camera. Options can change API key (blank retains current), triggers, model and all limits. The enable switch, cooldown number and model select update options and reload the entry. Reload clears live results and RAM image, not the ledger. Changes may interrupt an active request; its reservation is retained if usage is unavailable.

| Option | Default | Meaning |
|---|---:|---|
| Model | gpt-5.4-mini | Model supporting image inputs and Responses strict JSON schema. |
| Language | sk | Description language sk, en, cs. |
| Mode | event | event, interval, manual, hybrid (event + interval). |
| Frames | 3 | 1–5 snapshots per API call. |
| Frame gap | 1 s | Delay between frames. |
| Cooldown | 15 s | Minimum between start times; manual also obeys it. |
| Interval | 60 s | For interval/hybrid. |
| TTL | 90 s | After this, current detections are unknown. |
| Daily limit | 200 | Requests attempted, UTC calendar day. |
| Monthly budget | 10 USD | Per entry, UTC calendar month. |
| Max image side | 1024 px | Downscale after masking and cropping. |
| Deduplicate | true | Skip exact matching JPEG batch within current TTL and 120 s; manual bypasses. |
| Keep image | false | Last processed snapshot retained in RAM only, optional image entity. |
| History | true | Last 100 metadata records, recent 10 available on history sensor. |
| Enabled | true | Must explicitly authorize cloud transfer. |

Each trigger can select multiple binary sensors. The four lists are combined (OR), not category filters; an input event starts the same full-scene analysis. Use event mode if at least one source is configured, or manual/interval/hybrid otherwise.

## Custom categories

Enter JSON in **Custom categories** in Configure. Stable lowercase IDs, unique, up to 12 custom entries. Do not use identifying or sensitive personal criteria. Examples:

    [
      {"id":"garage_open","name":"Garage open","type":"binary","prompt":"Is the garage door visibly open?"},
      {"id":"free_spaces","name":"Free spaces","type":"count","prompt":"Count clearly empty marked parking spaces in the visible area."},
      {"id":"bin_condition","name":"Bin condition","type":"text","prompt":"Describe only the visible fill level of the refuse containers."},
      {"id":"collection_activity","name":"Collection activity","type":"event","prompt":"Is a refuse truck visibly lifting or emptying a bin? Return null when not clear."}
    ]

binary → binary sensor; count → numeric sensor and binary presence sensor; text → text sensor; event → binary sensor and included in positive-detection events. All are added on reload. Event output is an observed predicate, not a video-tracked action.

## Privacy masks and crop

Normalized coordinates [left, top, right, bottom] from 0 to 1 after EXIF orientation. Rectangles refer to the original snapshot, before crop and resize.

Mask multiple regions (paint black):

    [[0.0,0.0,1.0,0.20],[0.78,0.35,1.0,0.9]]

Optional crop to the relevant region:

    [0.05,0.20,0.95,0.95]

Empty crop means full image. Use only a permitted field of view. Static rectangles are not automatic face/plate blurring. Enable the last image entity temporarily to inspect the actual processed snapshot locally; first test with a harmless scene if necessary.

## Entities and events

HA assigns IDs from the device and translated entity names; check the device's entity list. Each has a stable unique ID. Built-in categories expose both presence and count. Metrics: description, last analysis, status, today calls, monthly estimated cost, uncertain cost reserve, latency, last trigger/error and history. Controls: analysis switch, analyze-now button, cooldown number, model select. Optional image entity shows last masked image until reload/restart.

Event entity type detection; bus event skycom_ai_vision_detection with entry_id, camera, categories (newly positive IDs), objects, description, timestamp and trigger. There is no guarantee that a positive event is a new arrival; it means a category has become positive since the previous valid result.

Statuses: idle, disabled, capturing, analyzing, ready, expired, daily_limit, monthly_limit, error. API errors: authentication, permission, rate_limit, http_error, incomplete_response, refusal, invalid_response, network_or_response_error. No raw API bodies or credentials in logs. A failed request with unknown billing retains its reservation. Rate limit backoff 120 seconds, authentication/permission 300 seconds.

Built-in model prices use standard rates verified on the official model pages (2026-12-14): GPT-5.4 mini 0.75/4.50, GPT-5.4 2.50/15, GPT-5.2 1.75/14 USD per million input/output tokens. For another compatible model enter ID plus its own prices; no automatic catalog or capability verification. Model IDs may be retired. Verify provider billing before use.
