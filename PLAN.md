# Implementation checklist
- [x] 0 Empty main, Windows build 26300, i7-1360P, 655 GB free. Git 2.56.1, Docker CLI 29.10.1, Python 3.14 default, uv 3.12, no active nvm Node or Ollama. RAM per owner. Free tiers provisional pending account checks.
- [x] 1 Contracts in domain.py and docs/architecture
- [x] 2 FastAPI and Alembic persistence
- [x] 3 Transactional event processor and rules
- [x] 4 Isolated model clients
- [x] 5 React shell and six views in web
- [x] 6 Failure paths and tests
- [x] 7 Isolated evaluation and labels
- [x] 8 Documentation and evidence
- [x] 9 Local acceptance smoke
- [ ] 10 Approved provider activation
- [ ] 11 Owner acceptance
- [ ] 12 Approved publishing and deployment
Use a single synchronous local worker, durable intake before inference, separate evaluation stores and synthetic data only.

## Phase record
|Phase|Evidence|Outstanding|
|---|---|---|
|0|Workspace and tools inspected. requirements.lock and npm lock generated.|Docker engine offline. Account limits require owner verification.|
|1|Schemas imported and sample normalized. Five Archify descriptions in docs/architecture.|Owner visual review.|
|2|SQLite migration, health and drift checks passed.|Supabase URL and PostgreSQL verification.|
|3|Hot and replay smoke, route and identity tests passed.|Real delivery is outside the assignment.|
|4|Three SDK boundaries stubbed. Mock and unavailable paths tested.|Explicit provider approval and connectivity.|
|5|Six React views, TypeScript build and responsive Chrome smoke passed.|Manual control coverage and bundle splitting.|
|6|Consent, failures, retries and progress tested. 23 total tests at handoff.|Authentication and distributed controls before public use.|
|7|36 fixtures and approved 72-event offline evaluation saved. C06 follow-up test passed.|Live two-prompt study.|
|8|README, docs, compliance evidence, prompts and five Archify outputs prepared.|Owner review.|
|9|Local preview health, playground URL, mock report and zero starting leads verified.|Manual acceptance per docs/testing.|
|10–12|Configuration, demonstration and release guidance prepared.|No live calls, model download, remote push or deployment authorized.|
