# Prewise Digital · Local verification and handover

**Overall status — Blocked on external verification.** This is a local inspection build. The remote database and hosted providers have not passed acceptance. No publishing, billing, deployment or real outreach occurred.

## 1. Retained components
The existing repository retains its original three commits, six React routes, FastAPI workflow, original SQLite records, 36-case dataset, v1/v2 prompt pack, safety overrides, rubric and five original Archify exports. C01, C07 and C13 were accepted by the owner. The baseline report remains in docs/testing/mock. All synthetic browser exercises used disposable storage.

## 2. Changes
The CRM simulator and authenticated endpoint have separate event namespaces. A server-side field map accepts vendor payloads without changing normalization. CRM ID is context only. The operator can manually switch configured Gemini profiles in System & audit for the current process. Free-only checks scope authorization by provider, profile and model. Hosted safety refusals end automated processing. New history tables retain qualification attempts, follow-up purpose and integration activity. Earlier events remain in the original receipt and outbox tables. No destructive backfill was run.

The playground displays actual stage hints, retry signals, replay and failure states. Fast execution can skip intermediate frames. The browser uses a shared responsive layout, theme switch and live data. [Captioned demonstration](Prewise-demo.mp4) uses 24 real browser captures from the mock build, 10 seconds per scene, silent, 240 seconds total. Reproduce with demo_video.py and optional imageio-ffmpeg 0.8.2. Original diagrams passed their archived Archify checks. [Updated schema](architecture/schema.html) also passed Archify finalize and browser checks.

## 3. Ollama
Installed the Authenticode-verified Ollama Inc. Windows installer under the local user on Windows build 26300 with i7-1360P. CLI and localhost:11434/api/version both reported 0.40.23. The only downloaded model was qwen3:4b (359d7dd4bcda, 2.5 GB). The pull verified successfully. ollama ps reported 100% CPU, 4096 context and 3.2 GB model allocation. That figure is not peak system RAM. Requests were sequential.

The initial CLI command was stopped after prolonged reasoning. A second invocation returned OK with extra text. The initial local_probe.py /api/chat schema probe took 13.2 seconds and 75 generated tokens. It produced valid JSON but missed the need and put the email under authority. The application now rejects that misplacement. A first prompt revision returned incomplete fields at confidence zero. The final Ollama adapter requires explicit nullable fields and describes their meaning. A direct C01 adapter test returned Mira Shah, the correct synthetic email, SEO, 2500, USD, next week, founder and confidence 0.95 in 16.13 seconds with 348 total tokens. It passed the application validator. The amount and currency were separate, so strict string matching against USD 2500 would differ. This was a local adapter check only, not a full live evaluation or a general accuracy estimate.

Verified OLLAMA_ENABLED=true and LLM_MODE=mock. The CRM token was generated privately using secrets.token_urlsafe(48).

## 4. Supabase — Blocked
The connector returned only the organization Prewise-lead-automation and zero projects. The requested Mahesh AI Labs / prewise-lead-automation was unavailable. No alternate project was created or modified. DATABASE_URL was absent. There is no verified remote schema, write test or production connection.

Local SQLite migrated to 9a21bc913a71 and passed alembic check. [PostgreSQL SQL](../migrations/postgres.sql) was rendered offline for a fresh schema only. Do not execute it on an existing schema without inspection. It enables row-level security and removes public browser access. Use an appropriately privileged backend owner and restricted client grants. For an existing installation inspect migrations and tables, back up, then use Alembic only after confirming the target. Do not run both the SQL script and Alembic initialization.

From the correct project Connect panel copy the **PostgreSQL session pooler URI** with encoded password, port 5432 and sslmode=require into DATABASE_URL. Do not use a publishable key or service-role JWT. SUPABASE_URL alone cannot connect SQLAlchemy. After confirming the target use alembic upgrade head, alembic check and python verify_postgres.py. The last command verifies table presence, inserts a synthetic marker, reads it back and rolls it back. It does not seed the evaluation dataset. Use api:app for database integration. preview.py always uses local SQLite.

## 5–6. Provider IDs and configuration
The private file is %LOCALAPPDATA%\Prewise\providers.env. Server process variables take precedence. Use [configuration instructions](configuration.md) and [API examples](API.md). Keep LLM_MODE=mock, FREE_ONLY_MODE=true, ALLOW_PAID_API_USAGE=false and CONFIRMED_FREE_PROVIDERS empty during inspection. No Gemini project IDs are required.

|Priority|Model|Status|
|---|---|---|
|Groq|openai/gpt-oss-20b|Requires user API key|
|Selected Gemini profile|gemini-3.6-flash|Requires user API key|
|Optional lighter candidate|gemini-3.5-flash-lite|Implemented but not live-tested. Requires explicit model selection and independent eligibility check.|
|Ollama|qwen3:4b|Implemented and tested on one synthetic lead|

## 7–8. Verification
38 automated tests passed. Vite and TypeScript built successfully with a 710 kB minified JavaScript chunk warning. Chrome smoke covered four routing cases, all six views at 1440, 820 and 390 px, theme switching and CRM simulation. C24 returned zero points and HANDED_OVER with no follow-up. These checks cover specific scenarios and do not guarantee detection of all attacks.

[Latest measured offline comparison](testing/verified/report.md) and raw outputs are separate from the [original baseline](evaluation_report.md). Each pass saw 6 Hot, 14 Warm and 16 Cold labels. Both had 100% accuracy, Hot recall, annotated field exact match, routing, duplicate and safety checks. Mean ingestion times were 7.30 and 7.51 ms. The earlier C06 location mismatch did not recur. No API tokens or costs were measured. The simulator ignores prompt wording, so these results cannot identify a superior prompt.

## 9–11. External dependencies and limitations
Groq and Gemini SDK request contracts were tested with stubs. No hosted inference was attempted. Add GROQ_API_KEY and the authorized GEMINI_API_KEY_1 through GEMINI_API_KEY_3 locally. Check each account dashboard for actual eligibility and limits before requesting approval for a single synthetic test. The published model lists do not prove eligibility. No automatic account rotation occurs.

The application has no operator authentication and is restricted to loopback. Rate limits and progress hints are process-local. Real social messaging, booking, Telegram, Forms and CRM synchronization are unconnected. Only generic inbound CRM is implemented. Delivery remains simulated. GitHub publication and deployment require separate approval.

## 12–13. Start and evaluate
From project-root PowerShell with the installed environment run
```powershell
$env:Path="$PWD\.venv\Scripts;$env:Path"
python preview.py
```
Open http://127.0.0.1:8010. If already running, use the existing server. For a new frontend build run npm --prefix web run build. In a separate terminal with the same PATH, python -m pytest -q runs the suite and python browser_test.py exercises Chrome. With mock mode and local DATABASE_URL, python evaluate.py previews the workload. python evaluate.py --approve performs the two offline passes. Live comparison requires separate approval for 72 event evaluations with a ceiling of 144 model requests including repair attempts, subject to provider limits. Do not run that workload without approval.

## 14. Acceptance
- [x] Preserve C01 consultation, C07 follow-up and C13 park.
- [x] Verify C24 review and no simulated send in automated tests.
- [ ] Inspect C24 manually. Use C34 after C07, then C35 for replay and C36 for the cap.
- [ ] Verify STOP with a new synthetic address, then a fresh enquiry under that address.
- [ ] Inspect CRM mapping, opt-out, review closure, dashboard, theme and audit history.
- [ ] Check the four-minute demo, current diagram and prompt pack.
- [ ] Verify the correct Supabase project, then migration and rollback smoke.
- [ ] Confirm free account access and approve a single hosted request before any comparison.
- [ ] Review Git changes and authorize publishing only when ready.
