# Prewise requirement and evidence matrix

Local means exercised in the synthetic environment. Stub means the external boundary was replaced in a test. Manual means source or checklist evidence only. Pending requires authorization or external verification. Automated test names refer to test_platform.py unless otherwise stated.

|Requirement|Implementation|Automated evidence|Walkthrough|Status|
|---|---|---|---|---|
|Instagram DM and website form|api.py ingest routes, domain.py normalize|test_identity, test_routes|C01 and C24|Local|
|Shared event ID, source, time, status, raw event|Receipt, Lead and Activity in db.py|test_identity|Inspect original events|Local|
|Extract name, contacts, company, industry, need, budget, currency, timeline, authority and location|Qualification, rules.evidence, providers.parse|test_location_and_sender, mock field report, test_model|Inspect C06|Local fixtures and selected Groq examples|
|Missing facts, confidence, signals and 1–2 questions|rules.enrich, rubric.json|test_identity, test_routes|C07|Local|
|Persist history and qualification snapshots with constraints|db.py, migrations, workflow.process|alembic check, test_identity|Inspect tables and lead events|SQLite local, Supabase schema and health read-only|
|Normalize phone and email, avoid name-only merges, handle ambiguity|SupabaseCRM.identify|test_identity, test_phone_and_missing, test_collision|C07 then C34|Local|
|Event and outbox idempotency, payload conflicts|workflow.ingest, Receipt.key, Outbox.event_id|test_replay, test_identity|C35 and changed key|Local|
|Deterministic score, category, explanation, evidence, confidence and version|rules.score, rubric.json|test_routes, offline report|Calculate C01 and C07|Local|
|Hot consultation and booking state, configured slots only|workflow.process, Outbox.booking|test_routes, browser_test.py|Inspect C01 draft and slot settings|Local simulation, slots manual|
|Warm follow-up, Cold park|workflow.process|test_routes|C07 and C13|Local|
|Human requests, threats, complaints, abuse, ambiguous intent|rules.safety, Review|test_routes, C24–C29 mock report|C24 and review history|Local heuristic|
|Injection and false commitments|rules.safety, providers.parse, fixed outbound templates|test_model, test_routes|Try a score override|Local heuristic, hosted resistance pending|
|FSM and operator review controls|domain.edges, api.update|test_actions|Hand over then close|Local|
|Opt-out, sender suppression and two-send cap|workflow.process, api.retry|test_identity, test_location_and_sender|C36 and STOP|Local for recognized identities|
|Storage failure, rollback, retries, pending receipt recovery|workflow.ingest, api.recover|test_storage|Show forced 503 and replay|Local, initial failed write requires sender replay|
|Timeout, malformed response, repair, retry, fallback, quota|providers.ProviderManager|test_model, test_failure|Inspect fake timeout chain|Stub, live timing pending|
|Failed delivery queue and controlled retry|api.retry, Outbox, Error|test_delivery|Inspect failed and resolved states|Local simulation|
|Audit input, output, decision, action, prompt and model|Receipt, Activity, Audit and Outbox|test_identity, test_progress|System and lead history|Local|
|Input limits and rate limiting|api.guard|test_limits|413, 422, 429 tests|Local single process|
|Masking and secret isolation|api.state, workflow logging, .gitignore|git check-ignore, manual review|Masked list vs authorized local detail|Local only, no production access control|
|Groq, one active Gemini of three, optional Ollama, explicit free gate|providers.py, check_provider.py|test_sdk_contracts, test_multiple_profiles|Show disabled settings and no-call preview|Stub, accounts pending|
|Modular optional Meta, Forms, Telegram, website and CRM|domain protocols, api.state, docs/configuration.md|browser_test.py page check only|Integrations setup rows|Interfaces only|
|Overview metrics, charts and empty state|Home, GET /api/v1/state|browser_test.py|Compare before and after ingestion|Local|
|Leads search, sorting, filters, masked contacts and paging|Leads|browser_test.py page check|Filter and open lead|Manual controls|
|Playground, custom messages, progress and JSON|PlayPage, progress.py|test_progress, browser_test.py|Four-case demo|Local, polling can miss fast stages|
|Lead details, history, review and status changes|Detail, api.detail|test_actions, browser_test.py|Close review|Local|
|Evaluation UI, workload confirmation, matrix and failures|Evaluation, api.evaluate_mock|test_eval_isolation, browser_test.py page check|Inspect saved summary|Local CLI, UI rerun manual|
|System health, queue, audit, integration settings|System, providers.health|test_failure, test_delivery, browser_test.py|Show last observed provider state|Local, remote health pending|
|Shared responsive UI|frontend/src, React Router, Vite|build and browser_test.py|1440, 820, 390 px|Local smoke|
|36 multilingual and adversarial labelled JSON cases|cases.json|test_replay and approved evaluation|Inspect labels and source payloads|Local|
|Accuracy, matrix, precision, recall, extraction, routing, duplicates, latency, failure analysis|evaluate.py and docs/testing/mock|test_eval_isolation and approved evaluation|Open reports|Local, model cost unavailable|
|Two prompts, same provider, sequential explicit evaluation|docs/prompt_pack, evaluate.py|approved simulated comparison|Show workload estimate and raw reports|Live comparison pending|
|Free deployment, CORS, health, no public push|api.py, docs/configuration.md|Local health request, deployment manual|Explain cold start and URL settings|Deployment blocked pending approval and hardening|
|AI assistance disclosure and owner review|README, docs/demo.md|Manual|Discuss design choices and limitations|Disclosure written, owner review pending|

## Delivery package

|Deliverable|Location|Verification|Status|
|---|---|---|---|
|1 Runnable app and source|README.md, frontend, backend|Build, pytest and browser suite|Local mock|
|2 Product scope|docs/mini_prd.md|Review boundaries and metrics|Written|
|3 Architecture and workflow|docs/architecture/brief.md and five HTML, JSON and Mermaid sets|Archify automated finalize checks|Generated|
|4 Score policy|docs/scoring_rubric.md, rubric.json|test_routes|Local|
|5 Prompts and schema|docs/prompt_pack|test_model, test_sdk_contracts|Live comparison pending|
|6 Evaluation dataset, harness and report|cases.json, evaluate.py, docs/evaluation_report.md|36 events per pass|Offline measured|
|7 Reliability, testing and reflection|docs/testing/README.md, docs/reflection.md|160 tests and Chrome smoke|Manual acceptance pending|
|8 Demo, walkthrough and disclosure|docs/demo.md, README.md|Timed script and four browser examples|Presentation and owner sign-off pending|

[Four-minute silent, captioned video](Prewise-demo.mp4) verified at 240 seconds. The video uses local simulation only.

## Current submission checklist
|Required artifact|Location and evidence|Status|
|---|---|---|
|Public GitHub repository|Local commit history preserved|Publication approved for the specified public repository|
|Workflow diagram|architecture/workflow.html and architecture/schema.html, verified Archify outputs|Implemented and tested|
|Prompt pack|prompt_pack/v1.txt, v2.txt and schema.json|Versioned contracts and selected Groq observations|
|Scoring rubric|scoring_rubric.md and rubric.json|Implemented and tested|
|Evaluation report|testing/verified/report.md, v1.json, v2.json|Implemented and tested offline|
|Mini PRD|mini_prd.md|Written|
|3–5 minute demo|Prewise-demo.mp4, 2400 frames at 10 fps|Implemented and tested|
|Reflection|reflection.md|Written|

CRM field translation and isolation are covered by test_crm_mapping and test_simulator_isolation. Profile selection and safety checks use test_profile_guard and test_error_class. test_history_and_attack verifies C24. Backend health and schema verified on PostgreSQL. Committed writes remain untested. See [handover](FINAL_COMPLETION_REPORT.md).

## Qualification V3
Implemented and tested offline. See prompts/qualification/v3.md, domain.py, qualification_v3.py, providers.py and test_v3.py. The [comparison](testing/v3/README.md) covers the unchanged labelled cases, explicit evidence and rule-adjusted confidence. The earlier Groq C01 observation is preserved in evaluation_report.md. Historical Groq V3 C01 evidence is in testing/v3_1/historical_c01.json.

## Low-intent routing and audit
Implemented and tested offline in intent.py, workflow.py and test_routing.py. The [C13 report](testing/routing/c13_routing_fix.md) documents precedence, the preserved 65% boundary, saved-response replay and browser checks. Original live evidence is preserved.

## C35 webhook replay
Implemented and tested locally. workflow.ingest preserves the original result, rejects conflicting content with HTTP 409 and records a deduplicated rejection digest. test_c35.py verifies repeated delivery, distinct event IDs, retry, concurrency, opt-out, identity conflict and handover. See [counts and limitations](testing/c35_idempotency.md). Multi-worker and real delivery guarantees remain unverified.

## Cross-source opt-out
Implemented and tested in domain.py, workflow.py and api.py. test_c27.py verifies cancellation, dispatch-time consent, cross-source recognition, terminal suppression, historical replay and the in-flight race. See [security boundaries](security.md) and [C27 evidence](testing/c27_opt_out.md). Single-worker simulation only.

## C28 human review and transition controls

Verified offline in [test_c28.py](../tests/backend/test_c28.py) against rules.py, workflow.py, domain.py and api.py. Explicit requests, duplicate delivery, queue suppression, linked-source persistence, operator review continuity, rejection auditing and opt-out precedence passed. [Evaluation evidence](evaluation_report.md) covers queue-level responsibility. Named assignment, distributed workers and external delivery remain unverified.

## C29 sensitive-language handling

Verified offline by [test_c29.py](../tests/backend/test_c29.py). Silent review, identity retention, audit continuity, exact replay and prior opt-out precedence passed. [Evidence](testing/c29.md) covers mock mode and isolated SQLite only.

## Submission verification

[Final checks](FINAL_COMPLETION_REPORT.md) cover 160 passing tests, six Chrome pages at three widths, the five source PNGs, 11 PostgreSQL tables and backend health. [Three offline passes](testing/submission/report.md) used mock rules only. Source publication was approved. Deployment still requires separate authorization.
