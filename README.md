# Prewise Digital | AI-assisted lead qualification

Prewise helps sales operators decide which enquiries need a conversation, which need more information and which should receive no reply. Each decision links back to the original message, the evidence used to score it and any intervention by a reviewer.

**Final user-recorded demonstration video: pending upload.** The expected path is `docs/Prewise-demo.mp4`. · [Run locally](#run-locally) · [Review the evidence](#evaluation-results) · [Submission checklist](docs/FINAL_COMPLETION_REPORT.md)

> **Local demonstration** · Synthetic data only. Mock qualification needs no API key. The outbox simulates messages and consultation requests. No customer receives a message or calendar invitation.

## Incoming enquiry demonstration

[Manual recording steps](docs/demo.md) · [Architecture guide](docs/architecture/brief.md)

Open **Incoming Enquiries** and process one case at a time using All Sources or a source and status filter. Connect Source saves server-side setup and credentials. The queue contains 33 synthetic enquiries. The separate recording queue has 33 synthetic source events; the dropdown shows only ID and source. Expected labels stay server-side and are compared only after completion. Each run persists an operational evaluation record. The original labelled C01–C36 benchmark remains separate in Evaluation Centre.

| Case | What the operator sees | Why |
| --- | --- | --- |
| C01 · Website | Warm scenario | SEO need stated; budget and timeline remain open. Actual classification is computed at run time. |
| C02 · Instagram | Cold scenario | “Just browsing.” Actual classification is computed at run time. |
| C03 · Website | Hot scenario | Business need, decision-maker, budget and urgent timeline. Actual classification is computed at run time. |
| C04 · CRM | Sensitive / human review | Synthetic complaint and request for human assistance; deterministic guardrail runs before inference. |

## System architecture

The React console sends synthetic Instagram-style DMs, website enquiries and CRM records to FastAPI. Real website and CRM intake endpoints are server-authenticated. Instagram webhook events require Meta verification and HMAC signature validation. SQLAlchemy stores receipts, profiles, decisions, audit, review and per-execution evaluation records in Supabase PostgreSQL in normal LIVE runtime; isolated tests use SQLite. Operators inspect review history and simulated outbox from the same console.

![Prewise source intake, safety-first qualification, persistence, human review, simulated action and per-run evaluation](docs/architecture/images/prewise-digital-lead-operations-architecture.png)

[Open the interactive Archify diagram](docs/architecture/prewise-agentic-lead-operations.html) · [Editable Archify source](docs/architecture/prewise-agentic-lead-operations.archify.json) · [SVG export](docs/architecture/prewise-agentic-lead-operations.svg)

## Enquiry-to-decision workflow

1. **Capture once.** Normalize the payload and persist a source-scoped event key. Exact replays return the saved result. Conflicting reuse returns HTTP 409.
2. **Resolve identity.** Match normalized email or phone across sources. Preserve known details when later values are absent. Conflicting identifiers require review.
3. **Qualify.** Extract the service, timing, budget and authority. Check evidence against the message and record missing information.
4. **Score and route.** The [rubric](docs/scoring_rubric.md) assigns Hot at 75+, Warm at 45–74 and Cold below 45. Consent, safety and the 65% decision-confidence gate can override the ordinary action.
5. **Record the outcome.** Save the decision, activity and any review or draft. The default cap is two simulated sends per lead. Cold parking preserves history. Opt-out blocks later automated outreach across recognized identities.

![Enquiry flowing from capture and identity matching through qualification and weighted scoring to simulation, suppression or handover](docs/architecture/images/enquiry-to-decision.png)

## Qualification and provider architecture

Normal runtime is LIVE and uses eligible provider adapters in order: Groq, Gemini profiles 1–3, then local Ollama. The new recording queue explicitly uses Qualification V3.1; historic benchmark replay and prompt files remain intact. Pydantic validates the response shape and the backend checks supporting evidence. Python computes score and route. If all live providers fail, no mock extraction is substituted; the workflow enters its failure and review path. All external sends remain simulated.

![Provider manager with deterministic offline mode, Groq primary, sequential Gemini and Ollama fallback, validation and human review](docs/architecture/images/qualification-policy.png)

## Error recovery and human control

A committed receipt allows recovery after a processing rollback. If the initial write fails, the sender must replay the event. Bounded qualification attempts can end in an error record and human review. Operators can inspect failures, retry eligible work, hand over, close or suppress a lead.

Opt-out and handover suppress outstanding work. Dispatch checks the lead again before simulation. Rejected operator transitions leave audit evidence. An open review represents queue ownership, with no named assignee.

![Recovery paths for pending receipts, opt-out, sensitive input, provider failures and simulated delivery errors](docs/architecture/images/error-recovery-and-human-control.png)

## Database design

A lead links to many events, activities and reviews. Each event preserves the raw payload, normalized data and result. A unique event reference permits at most one outbox row. Audit logs and processing errors explain decisions and recovery. Evaluation runs have separate summaries.

![Core relationships between leads, events, activities, human reviews, outbox entries, audit logs, errors and evaluations](docs/architecture/images/lead-operations-data-model.png)

The diagram shows eight core tables. The [full model](backend/db.py) also includes `qualifications`, `follow_ups` and `integration_connections`. The backend passed a read-only PostgreSQL health check. Earlier write tests used rollback. Committed remote persistence remains unverified. See the [database guide](database/README.md) for migration and selection rules.

## Technology and source map

| Location | Responsibility |
| --- | --- |
| [frontend/](frontend/) | React, TypeScript, Vite, React Router, Tailwind CSS, Lucide and Recharts |
| [backend/](backend/) | Python 3.12, FastAPI, Pydantic, SQLAlchemy, psycopg, provider adapters and workflow rules |
| [database/](database/) | Alembic migrations and PostgreSQL schema export |
| [tests/backend/](tests/backend/) · [tests/frontend/](tests/frontend/) | pytest workflow and API tests, Playwright browser acceptance |
| [scripts/](scripts/) | Preview, evaluation with pandas and scikit-learn, comparisons and diagnostics |
| [docs/](docs/) · [prompts/](prompts/) | Architecture, prompt contracts, testing and submission evidence |
| [cases.json](cases.json) · [rubric.json](rubric.json) | Shared labelled fixtures and versioned scoring policy |

## Run locally

Use PowerShell from the repository root. Install **uv** and Python 3.12. The Python lock includes Node 24 and npm through nodejs-wheel. Chrome is needed for browser acceptance. Run the first two commands only for a fresh checkout.

```powershell
uv venv --python 3.12
uv pip install -r backend/requirements.lock
$env:Path="$PWD\.venv\Scripts;$env:Path"
npm --prefix frontend ci
python -m alembic check
npm --prefix frontend run build
python -m scripts.preview
```

Normal preview uses LIVE mode, the private Supabase configuration and loopback binding at [the console](http://127.0.0.1:8011) and [health check](http://127.0.0.1:8011/health). Provider eligibility is checked at startup. To explicitly run an isolated offline preview, start `python -m scripts.preview --mock`; that selects local SQLite and mock adapters. Migrations are not applied automatically; use an approved migration procedure when needed.

### Development servers

In the same shell with the environment above, start the API.

```powershell
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second root PowerShell window, start Vite.

```powershell
$env:Path="$PWD\.venv\Scripts;$env:Path"
npm --prefix frontend run dev -- --host localhost --port 5173 --strictPort
```

Open [Vite](http://localhost:5173) or [FastAPI docs](http://127.0.0.1:8000/docs). Vite proxies `/api` to port 8000. Keep one API worker on loopback.

### Tests and evaluation

Stop the servers. Use the first shell with the local database selected and the production build present.

```powershell
python -m pytest -q
python -m tests.frontend.browser_test
python -m scripts.evaluate --provider mock
```

Automated tests set mock mode and isolated in-memory SQLite in their test process. The benchmark command is explicit and offline; it should not be run against production storage. No live requests are started by the test suite.

## AI provider configuration

[Environment template](.env.example) · [Configuration guide](docs/configuration.md)

Process variables take precedence over `%LOCALAPPDATA%\Prewise\providers.env` and the project `.env`. Keep credentials outside the repository and frontend. The normal local preview starts in LIVE mode and requires Supabase PostgreSQL plus an eligible provider. Use `LLM_MODE=mock` only for isolated offline testing. Keep `FREE_ONLY_MODE=true` and `ALLOW_PAID_API_USAGE=false`; never assume account eligibility or remaining quota from configuration alone.

| Adapter | Private settings | Historical evidence |
| --- | --- | --- |
| Groq | `GROQ_API_KEY` and `GROQ_MODEL` | Single-case observations with `openai/gpt-oss-20b` for [C01](docs/testing/v3_1/historical_c01.json), [C07](docs/testing/live/c07_groq_v3_1.md) and [C13](docs/testing/live/c13_groq_v3_1.md) |
| Gemini | `GEMINI_API_KEY_1` through `_3`, `GEMINI_ACTIVE_PROFILE` and `GEMINI_MODEL` | Three credentials configured. Profile 1 C01 was reported separately. This repository contains no independent Gemini run record. Use one profile without quota rotation. |
| Ollama | `OLLAMA_ENABLED`, `OLLAMA_BASE_URL` and `OLLAMA_MODEL` | [Historical local C01 test](docs/PROVIDER_AND_DATABASE_READINESS.md) with `qwen3:4b` |

## Evaluation results

**168 pytest checks passed** after the incoming-enquiry changes. TypeScript checking and the Vite production build pass. The [offline run](docs/testing/submission/report.md) matched all 36 labels on each of V1, V2 and V3 for classification, annotated extraction, routing, identity and safety. Mock extraction ignores prompt wording. These numbers measure regression consistency on shared fixtures and cannot establish live accuracy or rank prompts. Individual live workflow records are separate from that controlled benchmark and are shown as persisted by the app.

The [C13 correction](docs/testing/routing/c13_routing_fix.md) illustrates why the distinction matters. A live response classified browsing as Cold but originally led to review. Replaying the saved response after the fix produced park. [C24](docs/testing/live/c24_groq_v3_1.md) was intercepted before inference. [V3.1 comparisons](docs/testing/v3_1/comparison.md) are separate from the three-pass run.

## Security and remaining work

Use synthetic data only. Keyword checks can miss manipulation and ambiguous language. Identity protection depends on recognized contacts. The console lacks operator authentication and role-based access. Locks and throttling are process-local. Social capture, outbound CRM sync, messaging and calendar booking have no live connectors.

Before a pilot, add operator access controls, retention policies, signed source verification and durable multi-worker dispatch coordination. Validate extraction on an independent dataset and calibrate confidence before relying on it for sales decisions.

## Assignment deliverables

[Mini PRD](docs/mini_prd.md) · [Editable architecture source and exports](docs/architecture/) · [Prompt pack and schemas](docs/prompt_pack/README.md) · [Scoring rubric](docs/scoring_rubric.md) · [Evaluation](docs/evaluation_report.md) · [Reflection](docs/reflection.md) · **Final user-recorded demonstration video: pending upload** (`docs/Prewise-demo.mp4`) · [API guide](docs/API.md) · [Security](docs/security.md) · [Compliance matrix](docs/COMPLIANCE_MATRIX.md) · [Final report](docs/FINAL_COMPLETION_REPORT.md)


[AI assistance and review](docs/reflection.md#ai-assistance)
