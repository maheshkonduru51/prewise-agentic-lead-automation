# Operator API

Use the loopback API explorer at /docs. The inspection build has no multi-user authentication. Do not expose these routes publicly.

|Method and path|Purpose|
|---|---|
|GET /health|Storage reachability and dialect|
|GET /api/v1/state|Operator snapshot, profiles, integration state and evaluation summary|
|GET /api/v1/evaluation/benchmark|Labelled benchmark metadata for Evaluation Centre; not part of incoming enquiry state|
|POST /api/v1/ingest/website|LIVE website JSON with event_id, enquiry, optional name/email/phone/company and consent; requires X-Website-Token and server config|
|POST /api/v1/ingest/website-simulated|Isolated synthetic website recording input|
|POST /api/v1/ingest/instagram-simulated|DM with event_id, sender and message.text|
|POST /api/v1/ingest/crm|Inbound server request with X-CRM-Token and mapped fields|
|POST /api/v1/ingest/crm-simulated|Local synthetic CRM test, canonical keys including crm_id|
|GET /api/v1/integrations/instagram/webhook|Meta subscription challenge verification using META_VERIFY_TOKEN|
|POST /api/v1/integrations/instagram/webhook|Meta inbound messaging events; validates X-Hub-Signature-256 against raw body before ingest|
|POST /api/v1/ingest/instagram-simulated|Local synthetic Instagram recording input|
|POST /api/v1/ingest/replay/{case_id}|Replay one stable synthetic event|
|GET /api/v1/progress/{key}|Poll current stage using the 36-character X-Workflow value from intake|
|GET /api/v1/leads/{id}|Original events, results, actions, transitions, reviews and outbox|
|POST /api/v1/leads/{id}/{action}|Apply an allowed operator action from the detail response|
|POST /api/v1/profile/{profile}|Select a configured Gemini profile 1–3 in this server session|
|POST /api/v1/retry/{id}|Retry an open processing error after suppression checks|
|POST /api/v1/recover/{id}|Recover an incomplete event receipt|
|POST /api/v1/evaluate|Run the 36-case local mock comparison across V1, V2 and V3 (108 events in total)|

CRM_FIELD_MAP accepts a flat JSON object mapping canonical names to external keys. For example use
```
CRM_FIELD_MAP={"event_id":"submission","crm_id":"customer","enquiry":"message","email":"address"}
```
Then submit submission, customer, message and address. The external CRM ID is evidence only. The sender must use stable event IDs and retry the same payload on 503. Different payloads under a reused key return 409. Invalid mappings or payloads return 422. A missing configured token disables the CRM endpoint. Keep the token in server-side configuration only. For local tests use the simulator, never a real contact.

For a real website, set `WEBSITE_INGEST_TOKEN` and `WEBSITE_ALLOWED_ORIGINS` on the backend. Use a same-origin server handler/proxy to forward the form; never ship the bearer token to browser JavaScript. `consent: true` is required for LIVE website intake. Instagram requires Meta app setup, a verification token and app secret; verify the subscription and a real signed inbound event before treating it as connected. A Meta access token is kept server-side, but outbound Instagram messaging is not implemented. The generic CRM endpoint implements inbound token authentication and field mapping only; CRM-specific outbound API calls and remote connection tests are not implemented. Keep all local preview servers bound to loopback.
