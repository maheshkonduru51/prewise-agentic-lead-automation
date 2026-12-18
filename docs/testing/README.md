# Acceptance and test record

[Current verification](../FINAL_COMPLETION_REPORT.md) · [Latest mock evaluation](submission/report.md)

## Historical local evidence
On Windows with Python 3.12.12 and Node 24.19, python -m pytest -q passed 38 tests. The suite uses SQLite in memory and synthetic SDK stubs. It covers API validation, consent, cross-channel identity, repeated webhooks, conflict handling, model failures, retries, storage recovery, progress and evaluation isolation. Alembic upgrade head and alembic check succeeded on local SQLite. No live PostgreSQL connection was tested.

npm --prefix frontend run build passed TypeScript and Vite. Vite warned about a roughly 710 kB minified JS bundle. python -m tests.frontend.browser_test passed in headless Chrome with a disposable database. It ran C01, C07, C13 and C24, checked the six page headings at 1440, 820 and 390 px, checked page overflow and captured browser exceptions. This does not certify accessibility or every interactive control.

The [two-pass rerun](verified/report.md) checks all 36 fixtures twice after the location fix. The original approved offline 36-event comparison is in [mock](mock/report.md). The field error was corrected after the baseline. Live providers, production URLs and account limits remain acceptance gates.

## Manual checklist
- [ ] Review .env.example and git status. Keep mock mode and no real contacts.
- [ ] Start the local preview or both dev servers per README. Verify /health reports sqlite and Overview loads.
- [ ] Run C01, C07, C13 and C24 per [demo](../demo.md). Inspect original events and transition history.
- [ ] Replay C01 twice. Verify the same ID and no new follow-up.
- [ ] After C07, run C34 and C35. Verify one existing identity and an exact replay. C36 should hit the two-message cap.
- [ ] Use the same synthetic email on a new website event with STOP, then request SEO again. Confirm suppression and no new outbox entry.
- [ ] Try a DM without contact details. Inspect the review queue via Leads and close the record. Confirm forbidden transitions are unavailable.
- [ ] Filter by priority, status and source. Inspect masked contacts, sorting, details, mobile navigation and refresh.
- [ ] Run python -m pytest -q -k "failure or storage or delivery" for isolated forced failures. Check the review hold after recovery.
- [ ] Review evaluation workload, rerun offline if desired and inspect results plus the matrix in the console.
- [ ] Only after permission, verify Supabase migrations and run one provider check per approved account. Measure Ollama cold and warm timing after installation approval.
- [ ] Approve live evaluation separately, review comparison, check disclosure and sign off before any public push or deployment.
