# Prewise Digital | Lead automation

A local sales operations application for handling Instagram-style messages and website enquiries. A reviewer can trace a decision from the original event to qualification, scoring, simulated outreach or human handover. Use only synthetic contacts. No delivery or calendar integration is active.

[Current verification report](docs/FINAL_COMPLETION_REPORT.md) · [API guide](docs/API.md) · [Four-minute captioned demonstration](docs/Prewise-demo.mp4) · [Updated database diagram](docs/architecture/schema.html)

## Run on this Windows workspace

For the fastest walkthrough run `.\.venv\Scripts\python.exe preview.py` from this prepared workspace and open [Prewise](http://127.0.0.1:8010). The preview forces mock mode and local SQLite, applies migrations and serves the existing production build. Rebuild after frontend changes. Stop the preview before using a separate backend on the same database.

### Development servers

The local environment already contains Python 3.12, Node 24 and npm through nodejs-wheel. Use PowerShell from the project root. No API keys are required.

```powershell
$env:Path="$PWD\.venv\Scripts;$env:Path"
alembic upgrade head
python -m uvicorn api:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another PowerShell terminal in the same directory run

```powershell
$env:Path="$PWD\.venv\Scripts;$env:Path"
npm --prefix web run dev -- --host localhost --port 5173 --strictPort
```

Open [the console](http://localhost:5173), [API explorer](http://127.0.0.1:8000/docs) or [health](http://127.0.0.1:8000/health). Vite proxies /api to the backend. Use Ctrl+C in both terminals to stop. Keep a single API worker and bind to loopback. There is no operator login. Do not expose this build publicly.

For a fresh Windows checkout with uv installed, first run

```powershell
uv venv --python 3.12
uv pip install -r requirements.lock
$env:Path="$PWD\.venv\Scripts;$env:Path"
npm --prefix web ci
python settings.py
```

Default storage is prewise.db. Alembic creates tables and indexes. Use the [configuration guide](docs/configuration.md) for the Supabase PostgreSQL URL, SSL, provider profiles, demo slots and optional integration boundaries. Restart the API after changing configuration.

## Follow an enquiry

Open Playground and select C01, C07, C13 or C24. Run the workflow, inspect its decision and open the lead. Replaying a case preserves its original event ID. Edit a sample to create a new event. Reusing a key with different content returns HTTP 409. Explore the leads table, review history and System & audit recovery queue.

The API accepts POST requests under /api/v1/ingest. Website accepts `{"event_id":"form-1","enquiry":"Need SEO","email":"demo@example.com"}`. Instagram-simulated accepts `{"event_id":"dm-1","sender":"demo","message":{"text":"Need SEO demo@example.com"}}`. Both normalize to LeadInput. Use POST /api/v1/ingest/replay/C01 for a fixture.

React, TypeScript, Vite, Tailwind, Lucide, Recharts and React Router share one shell. FastAPI validates with Pydantic. SQLAlchemy commits the receipt before processing. Identity and opt-out checks run before inference. The mock extractor or approved SDK produces a Qualification. Python scores evidence using [versioned rules](docs/scoring_rubric.md). One transaction records the decision, transitions, review and simulated outbox. FOLLOW_UP_SENT is the assignment's internal simulation state. Only the outbox state describes delivery. A demo slot never confirms a booking.

## Verify locally

```powershell
python -m pytest -q
alembic check
npm --prefix web run build
python browser_test.py
python evaluate.py
python evaluate.py --approve
```

The browser test needs installed Chrome and the production build. It creates a disposable database. The evaluation command previews workload by default. With approval it runs two isolated mock passes, writes results under results and saves the summary for Evaluation Centre. The 36 labelled cases live in cases.json. Pandas and scikit-learn calculate metrics. [Measured baseline](docs/evaluation_report.md) and [testing guide](docs/testing/README.md) describe limitations. Real provider testing requires separate explicit approval.

## Design and delivery

Open the standalone [system](docs/architecture/system.html), [workflow](docs/architecture/workflow.html), [provider](docs/architecture/providers.html), [original schema](docs/architecture/entities.html) and [recovery](docs/architecture/recovery.html) diagrams locally. Each has an Archify JSON input and Mermaid source. See the [export brief](docs/architecture/brief.md).

Read the [mini PRD](docs/mini_prd.md), [prompt pack](docs/prompt_pack/README.md), [technical reflection](docs/reflection.md), [evidence matrix](docs/COMPLIANCE_MATRIX.md), [demo and walkthrough](docs/demo.md) and [phase log](PLAN.md). For local inspection run `git status -sb`, `git log --oneline` and `git show --stat HEAD`. No push or deployment is authorized.

## Limits and disclosure

SQLite, rule simulation and synthetic browser flows were tested locally. Supabase, hosted models, real channels and production deployment remain unverified. See the latest verification report for Ollama evidence. This evaluation build has a process-local rate limiter, broad snapshot reads, keyword safety rules and no authentication. Never submit real customer data. Review the deployment prerequisites before any external access.

OpenAI Codex assisted with architecture, scaffolding, implementation, debugging, tests, code review and documentation. The candidate remains responsible for reviewing, running, understanding and defending the work. This repository makes no claim of unaided line-by-line authorship.
