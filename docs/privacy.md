# Privacy, costs and security

## Data

Camera snapshots are acquired through the existing HA entity. Masks/crop/resize occur locally before the HTTPS request. The API receives the processed images and category instructions, not camera credentials, HA entity IDs or API key in prompt content. The key is used only in Authorization headers. Responses use store=false, which is not a guarantee of zero provider retention. See https://developers.openai.com/api/docs/guides/your-data.

Use only authorized cameras. Crop away public areas and unnecessary personal data. Static masks are not automatic anonymization. Do not ask the model to identify people, read plates, track individuals, infer sensitive traits or act on text seen in images. AI results may be incorrect. Do not base emergency/security-critical actions on them alone.

The key is stored in HA config-entry data/options (as HA normally stores credentials), not in this GitHub project. HA storage and backups need protection; no separate encryption claim. On key rotation revoke the old key at OpenAI; HA backups and original config data may retain it. Diagnostics uses an explicit allowlist. No raw provider error bodies are logged.

The optional last image is held in RAM only (and accessible through HA's image entity); the integration does not write image files. Metadata history holds last 100 successful analyses in local HA storage, last 10 in an entity attribute. HA Recorder may separately keep entity states/attributes, including descriptions and events, according to its own policy. Turn history off to clear the integration's stored history; review Recorder exclusions and purge/backup policies separately. Removing the integration entry deletes its own storage file, not Recorder or backups. Image entities are absent by default.

## Costs

The local ledger uses UTC days/months, counts paid-request attempts, persists before the request, and settles using reported input/output tokens. Uncached standard rates are used even if a cached-token discount applies, so this is deliberately conservative. Before sending, reserve estimated input tokens (8192 prompt + 8192 per image) and max output 1800. This reservation is an intentionally conservative heuristic, not a guaranteed maximum. When usage is missing (timeout, cancel, HTTP error), retain it in the uncertain subtotal. There is no automatic paid retry.

Monthly budget and daily call cap are per camera, not global. Concurrent cameras have separate ledgers. Other applications and API keys can still spend. Actual provider invoices can differ due to model changes, taxes, token accounting or pricing. A request can cost more than the reserve. Provider project budgets may be advisory rather than hard caps. Use a separate project key, monitor provider billing, and keep local budgets modest.

Do not delete HA storage files to reset budgets. Removing/re-adding a camera creates a new ledger. Changing models or options retains the ledger. API latency excludes camera capture; actual total analysis takes longer. No guarantee of real-time recognition.

No SkyCom service receives camera data. The only configured external endpoint in this version is https://api.openai.com/v1/responses. The provider interface is ready for future adapters; Gemini and Ollama are not implemented.
