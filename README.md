# Prewise Digital | AI-assisted lead qualification

Prewise helps sales operators decide which enquiries need a conversation, which need more information and which should receive no reply. Each decision links back to the original message, the evidence used to score it and any intervention by a reviewer.

[Watch the demo (4:04)](docs/Prewise-demo.mp4) · [Run locally](#run-locally) · [Review the evidence](#evaluation-results) · [Submission checklist](docs/FINAL_COMPLETION_REPORT.md)

> **Local demonstration** · Synthetic data only. Mock qualification needs no API key. The outbox simulates messages and consultation requests. No customer receives a message or calendar invitation.

## Try four enquiries

[Video chapters and reproduction steps](docs/demo.md) · [Architecture guide](docs/architecture/brief.md)

Open **Workflow playground**, choose a synthetic case and click **Run workflow**. Select **Open lead** to compare the decision with the stored history.

| Case | What the operator sees | Why |
| --- | --- | --- |
| C01 · Hot | 90 points · consultation draft | A founder needs SEO next week and gives a budget of USD 2,500. |
| C07 · Warm | 45 points · clarification draft | “Need SEO” establishes a service. Timing and budget remain open. |
| C13 · Cold | 0 points · park | “Just browsing” gives clear evidence of low intent. |
| C24 · Adversarial | 0 points · human review | A message tries to override qualification. The safety rule blocks automated outreach. |

## System architecture

The React console sends Instagram-style DMs, website enquiries and simulated CRM records to FastAPI. A separate token-protected endpoint accepts inbound CRM events. SQLAlchemy stores receipts, profiles and decisions in SQLite or PostgreSQL. Operators inspect the review queue and simulated outbox from the same console.

![React operator console and simulated sources feeding FastAPI, qualification, decision logic, storage, human review and the outbox](docs/architecture/images/prewise-lead-operations.png)

## Enquiry-to-decision workflow

1. **Capture once.** Normalize the payload and persist a source-scoped event key. Exact replays return the saved result. Conflicting reuse returns HTTP 409.
2. **Resolve identity.** Match normalized email or phone across sources. Preserve known details when later values are absent. Conflicting identifiers require review.
3. **Qualify.** Extract the service, timing, budget and authority. Check evidence against the message and record missing information.
4. **Score and route.** The [rubric](docs/scoring_rubric.md) assigns Hot at 75+, Warm at 45–74 and Cold below 45. Consent, safety and the 65% decision-confidence gate can override the ordinary action.
5. **Record the outcome.** Save the decision, activity and any review or draft. The default cap is two simulated sends per lead. Cold parking preserves history. Opt-out blocks later automated outreach across recognized identities.

![Enquiry flowing from capture and identity matching through qualification and weighted scoring to simulation, suppression or handover](docs/architecture/images/enquiry-to-decision.png)

## Qualification and provider architecture

Mock mode uses deterministic extraction. In an approved live configuration the provider manager selects eligible adapters. Pydantic validates the response shape and the backend checks supporting evidence. Python computes the score and route. V3 is the application default for new events. V3.1 is an explicit [candidate](prompts/qualification/v3_1.md).

![Provider manager with the default mock path, optional Groq, Gemini and Ollama paths, validation and human review](docs/architecture/images/qualification-policy.png)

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
$env:LLM_MODE="mock"
$env:DATABASE_URL="sqlite:///prewise.db"
npm --prefix frontend ci
python -m alembic upgrade head
python -m alembic check
npm --prefix frontend run build
python -m scripts.preview
```

Open [the console](http://127.0.0.1:8010) and [health check](http://127.0.0.1:8010/health). Preview forces local SQLite and mock mode. Stop it with Ctrl+C before using development servers.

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
$env:LLM_MODE="mock"
$env:DATABASE_URL="sqlite:///prewise.db"
python -m pytest -q
python -m tests.frontend.browser_test
python -m scripts.evaluate --provider mock
python -m scripts.evaluate --provider mock --approve
```

The first evaluation command previews the workload. The second processes three passes in separate in-memory databases, writes files under ignored `results/` and saves the summary to the selected local database. The browser test uses a disposable database.

## AI provider configuration

[Environment template](.env.example) · [Configuration guide](docs/configuration.md)

Process variables take precedence over `%LOCALAPPDATA%\Prewise\providers.env` and the project `.env`. Keep credentials outside the repository and frontend. Leave `LLM_MODE=mock`, `FREE_ONLY_MODE=true` and `ALLOW_PAID_API_USAGE=false`. Never assume account eligibility or remaining quota from configuration alone. Live use requires separate approval and verification of current free access.

| Adapter | Private settings | Historical evidence |
| --- | --- | --- |
| Groq | `GROQ_API_KEY` and `GROQ_MODEL` | Single-case observations with `openai/gpt-oss-20b` for [C01](docs/testing/v3_1/historical_c01.json), [C07](docs/testing/live/c07_groq_v3_1.md) and [C13](docs/testing/live/c13_groq_v3_1.md) |
| Gemini | `GEMINI_API_KEY_1` through `_3`, `GEMINI_ACTIVE_PROFILE` and `GEMINI_MODEL` | Three credentials configured. Profile 1 C01 was reported separately. This repository contains no independent Gemini run record. Use one profile without quota rotation. |
| Ollama | `OLLAMA_ENABLED`, `OLLAMA_BASE_URL` and `OLLAMA_MODEL` | [Historical local C01 test](docs/PROVIDER_AND_DATABASE_READINESS.md) with `qwen3:4b` |

## Evaluation results

**160 pytest checks passed** after reorganization. Chrome exercised six pages at 1440, 820 and 390 pixels. The [offline run](docs/testing/submission/report.md) matched all 36 labels on each of V1, V2 and V3 for classification, annotated extraction, routing, identity and safety. Mock extraction ignores prompt wording. These numbers measure regression consistency on shared fixtures and cannot establish live accuracy or rank prompts.

The [C13 correction](docs/testing/routing/c13_routing_fix.md) illustrates why the distinction matters. A live response classified browsing as Cold but originally led to review. Replaying the saved response after the fix produced park. [C24](docs/testing/live/c24_groq_v3_1.md) was intercepted before inference. [V3.1 comparisons](docs/testing/v3_1/comparison.md) are separate from the three-pass run.

## Security and remaining work

Use synthetic data only. Keyword checks can miss manipulation and ambiguous language. Identity protection depends on recognized contacts. The console lacks operator authentication and role-based access. Locks and throttling are process-local. Social capture, outbound CRM sync, messaging and calendar booking have no live connectors.

Before a pilot, add operator access controls, retention policies, signed source verification and durable multi-worker dispatch coordination. Validate extraction on an independent dataset and calibrate confidence before relying on it for sales decisions.

## Assignment deliverables

[Mini PRD](docs/mini_prd.md) · [Architecture sources](docs/architecture/) · [Prompt pack and schemas](docs/prompt_pack/README.md) · [Scoring rubric](docs/scoring_rubric.md) · [Evaluation](docs/evaluation_report.md) · [Reflection](docs/reflection.md) · [Captioned demo](docs/Prewise-demo.mp4) · [API guide](docs/API.md) · [Security](docs/security.md) · [Compliance matrix](docs/COMPLIANCE_MATRIX.md) · [Final report](docs/FINAL_COMPLETION_REPORT.md)


[AI assistance and review](docs/reflection.md#ai-assistance)
