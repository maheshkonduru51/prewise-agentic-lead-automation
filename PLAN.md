# Implementation checklist
- [x] 0 Empty main, Windows build 26300, i7-1360P, 655 GB free. Git 2.56.1, Docker CLI 29.10.1, Python 3.14 default, uv 3.12, no active nvm Node or Ollama. RAM per owner. Free tiers provisional pending account checks.
- [ ] 1 Contracts in domain.py and docs/architecture
- [ ] 2 FastAPI and Alembic persistence
- [ ] 3 Transactional event processor and rules
- [ ] 4 Isolated model clients
- [ ] 5 React shell and six views in web
- [ ] 6 Failure paths and tests
- [ ] 7 Isolated evaluation and labels
- [ ] 8 Documentation and evidence
- [ ] 9 Local acceptance smoke
- [ ] 10 Approved provider activation
- [ ] 11 Owner acceptance
- [ ] 12 Approved publishing and deployment
Use a single synchronous local worker, durable intake before inference, separate evaluation stores and synthetic data only.
