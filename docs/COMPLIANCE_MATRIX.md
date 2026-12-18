# Assignment compliance matrix

This matrix compares the original candidate assignment and the invitation email **“Next Step at Prewise Digital: Practical Assessment — AI Engineer (AI Workflows)”** (careers@prewisedigital.com, 16 Dec 2026) with repository code and available test evidence. The invitation allowed simulated integrations and requested a short demonstration. Synthetic examples and simulated delivery are used here. Status indicates implementation evidence, not a claim that external production services are operational.

| Requirement | Status | Implementation evidence | Test / report evidence | Remaining action |
|---|---|---|---|---|
| Website and Instagram-style intake | Complete | `backend/domain.py`, `/api/v1/ingest/website`, signed Meta webhook and simulated source routes in `backend/api.py` | `test_routes`, `test_identity`, `test_instagram_webhook_requires_signature` | Configure and verify an external website/Meta app before claiming a live source connection |
| CRM API intake and common schema normalization | Partial | `CRM`, `LeadInput`, `normalize`; authenticated inbound endpoint; generic mapping support | `test_crm_intake`, `test_crm_mapping`, `test_simulator_isolation` | Supply selected CRM details; outbound CRM upsert is not implemented |
| New ordinary-looking four-case queue, expected labels hidden | Complete | `backend/recording_cases.py`; Incoming Enquiries UI; unique `prewise-recording:<case>:<uuid>` key | `test_recording_queue_is_separate_and_records_each_run`; 4 synthetic cases | Manual owner run remains pending |
| Schema-validated extraction, evidence grounding, no invented facts | Complete | `Qualification`, `providers.parse`, `qualification_v3.py`, `rules.py` | `test_model`, `test_score_override_rejected`, `test_reject_misplaced_email`; offline V3.1 evidence | Validate broadly on an independent dataset before commercial use |
| Clarifying questions for missing critical fields | Complete | `Qualification.questions`, `rules.enrich`, prompt pack | C07 history; `test_routes`; offline evaluation reports | No outstanding code task identified |
| Supabase lead persistence and audit history | Complete for configured local runtime | SQLAlchemy models and workflow transaction; current readiness report confirms Supabase connectivity/schema | Historical insert/read/rollback report and existing four persisted synthetic records in `docs/FINAL_COMPLETION_REPORT.md` | Application role currently has BYPASSRLS and no general operator authentication; keep loopback-only |
| Cross-source deduplication and profile preservation | Complete in tested scope | `SupabaseCRM.identify`, `merge_profile`, normalized contacts | C34 profile preservation tests and C07→C34 report; `test_identity`, `test_collision` | Identity matches only recognized contacts; ambiguous contacts go to review |
| Event idempotency, replay and conflicting payload audit | Complete in single-process scope | Unique `Receipt.key`, replay result preservation, conflict digest | `test_c35.py`; `docs/testing/c35_idempotency.md` | Distributed/multi-worker idempotency not established |
| Defined status flow and operator review action | Complete in tested scope | `domain.edges`, `api.update`, `Review`, `Activity`, `Audit`; closing a reviewed lead records an operator activity timestamp | C28 tests and `test_actions` | No authenticated named operator assignment; resolution actor is the local operator role |
| Deterministic HOT/WARM/COLD score, reason and confidence | Complete | `rubric.json`, `backend/rules.py`, `backend/intent.py` | `test_routes`; three-pass offline report | Offline deterministic score is not model accuracy |
| HOT, WARM and COLD action routes | Complete as simulation | `workflow.process`, `Outbox`, cap and dispatch guards | `test_routes`, C36 tests, offline report | Real messaging, booking and calendar adapters are intentionally absent |
| Sensitive, human request, low-confidence and prompt-injection handover | Complete in tested scope | `rules.safety`, `needs_review`, pre-inference route | C24 and C27–C29 reports; `test_history_and_attack` | Keyword/heuristic guardrail is not a general guarantee; test hosted behavior only under separate approval |
| Provider timeout, malformed response, sequential fallback and free gate | Complete in tested scope | `backend/providers.py`, eligibility and one-attempt fallback path | `test_model`, `test_error_class`, `test_live_chain_is_sequential_and_single_attempt`, `test_live_chain_requires_independent_free_gemini_projects` | Dashboard quotas change; verify before every authorized live run |
| Supabase/SQLite failure recovery and retry | Complete in tested scope | receipt transaction, error queue, recovery and retry endpoints | `test_storage`, `test_failure`, `test_delivery` | Database recovery tests are isolated; no production failure injection |
| Follow-up cap and cross-source opt-out | Complete in tested scope | dispatch-time consent checks, `MAX_FOLLOWUPS`, source identity suppression | `test_c27.py`, `test_c36.py`, C27/C36 reports | External sender-specific consent reconciliation still requires source agreements |
| PII masking, secret isolation, limits, allowed origins | Partial | `api.state` masks contact; request size/rate guards; server-only credentials; signed Instagram webhook; website token + consent | `test_limits`, `test_external_origin`, new auth/webhook tests, secret review | No general user authentication, CSP/hardening review, independent penetration test or production retention policy |
| Website/Instagram/CRM connection setup and honest state | Partial | System → Real source connections; server config names; status distinguishes missing/configured/verified inbound; no frontend secrets | `test_live_website_requires_server_token_and_consent`, `test_instagram_webhook_requires_signature` | No external credentials supplied; no live website/Meta/CRM verification; CRM supports inbound only |
| Evaluation record after every completed enquiry | Complete | `Evaluation` row inserted within workflow transaction; state view shows historical C01/C07/C13/C24 and future records | `test_recording_queue_is_separate_and_records_each_run`; Supabase history read in app | New four rows appear only after owner manually executes each case |
| Controlled benchmark with ≥30 synthetic records and category minimums | Complete | Original `cases.json` kept unchanged: 36 records: 6 Hot, 6 Warm, 5 Cold, 6 Ambiguous, 3 Duplicate, 6 Sensitive, 4 Noisy | `docs/testing/submission/report.md`, `test_eval_isolation` | Existing fixture groups meet stated minima |
| Accuracy, confusion matrix, per-class precision/recall, HOT recall, extraction, routing, dedup, latency and failure analysis | Partial | Offline benchmark report includes classification matrix, per-class metrics, extraction, routing, dedup, latency and failure analysis | V1/V2/V3 mock report; V3.1 comparison docs | Shared deterministic mock rules make these regression consistency metrics, not independent model-quality estimates |
| Compare at least two prompt versions/models on same data | Partial | Separate controlled offline prompt comparisons; historical single-case hosted records | `docs/testing/v3_1/comparison.md`, `docs/evaluation_report.md` | No controlled live multi-prompt full-dataset comparison; do not rank prompts from one case |
| Cost per lead and representative live latency | Missing | Provider token counts/latency are recorded when returned; cost field unavailable in offline report | Historical single-case live observations | Add current pricing and provider billing data, then measure authorized representative traffic; no fabricated estimate |
| Prompt pack, schemas, scoring rubric, mini PRD and reflection | Complete | `prompts/`, `backend/domain.py`, `rubric.json`, `docs/mini_prd.md`, `docs/scoring_rubric.md`, `docs/reflection.md` | Repository files and regression suite | Owner should be able to explain and defend design choices |
| Architecture diagram with editable source and export | Complete | Archify source, interactive HTML, SVG and PNG under `docs/architecture/` | README embeds PNG; source citations pin the implementation commit; Archify checks passed and dark desktop image inspected | Verify hosted preview after publication |
| Genuine 3–5 minute screen recording | Missing / pending owner recording | README states “Final user-recorded demonstration video: pending upload.” Existing preview archived separately | `docs/demo.md` has exact manual sequence | Owner manually records four cases and uploads `docs/Prewise-demo.mp4` |
| Full automated tests and frontend checks | Complete for this revision | Tests isolate SQLite/mock; typecheck and Vite build | See `docs/FINAL_COMPLETION_REPORT.md` for actual run totals | Re-run after any owner changes |
| Public GitHub repository | Authorized publication in progress | Existing remote and `main` branch retained | Final completion report will include final remote revision | Push the reviewed documentation and architecture assets |

## Limits that affect assignment claims

- Synthetic offline metrics are regression checks because the deterministic mock reuses the application rules. They do not establish LLM accuracy, calibration, or prompt superiority.
- Groq/Gemini/Ollama observations are small, historical examples; there is no independent live benchmark or measured cost per lead.
- Website, Instagram and CRM are not presented as externally connected without source verification. Inbound Meta events require a valid HMAC and handshake; outbound social/email/calendar and external CRM writes are not implemented.
- Supabase is the normal LIVE database and SQLite is limited to explicit offline tests. The current server remains loopback-only; authentication, RLS role hardening and production retention require work before a public deployment.
- No live inference is executed by this implementation or regression run. The owner will manually run the four-case recording sequence.

## Evidence links

- [Final completion and runtime report](FINAL_COMPLETION_REPORT.md)
- [Offline evaluation report](evaluation_report.md)
- [Original 36-case benchmark results](testing/submission/report.md)
- [Security boundaries](security.md)
- [Manual screen recording guide](demo.md)

## Final architecture artifact

The repository-backed architecture overview is available as [interactive HTML](architecture/prewise-agentic-lead-operations.html), [PNG](architecture/prewise-agentic-lead-operations.png), [SVG](architecture/prewise-agentic-lead-operations.svg) and [editable Archify JSON](architecture/prewise-agentic-lead-operations.archify.json). Archify validation, delivery and automated browser checks passed; the dark desktop capture was visually inspected. Sources are pinned to revision `abd2bffa94496569b4ada88dfecc5b6a3d2eb81d`.

## Final intake update

The [33-case queue](../backend/recording_cases.py) is separate from the 36-case benchmark. Source setup stores credentials on the server and waits for verified inbound traffic. Outbound integrations remain simulated. See the [final report](FINAL_COMPLETION_REPORT.md) for the reset scope.
