# Prewise Digital | Submission readiness

**Local verification passed.** The owner approved source publication to [maheshkonduru51/prewise-agentic-lead-automation](https://github.com/maheshkonduru51/prewise-agentic-lead-automation) on main. The final pre-publication run passed 160 tests in 31.73 seconds, the TypeScript and Vite build and six-page browser acceptance. No deployment, AI inference, customer communication or production writes were part of the publication checks.

[Installation and tour](../README.md) · [Compliance matrix](COMPLIANCE_MATRIX.md) · [Earlier handover preserved for historical context](HISTORICAL_HANDOVER.md)

## What changed

| Directory | Contents |
| --- | --- |
| [frontend](../frontend/) | Vite project, source, lockfile and TypeScript configuration |
| [backend](../backend/) | FastAPI, workflow, providers, models, validation and locked Python dependencies |
| [database](../database/) | Migration history and SQL snapshot |
| [tests](../tests/) | Backend unit and integration tests plus frontend browser acceptance |
| [scripts](../scripts/) | Preview, evaluation, comparison, demo and verification entry points |
| [docs](./) and [prompts](../prompts/) | Guides, evidence, diagrams and versioned qualification prompts |

The shared dataset, scoring policy, Alembic configuration and environment template stay at the root. Existing ignored dependencies, caches, databases and old build output stayed in place. Reinstall frontend dependencies from the lockfile. No CI workflow, Dockerfile or deployment manifest required migration.

## Verification after relocation

| Check | Evidence |
| --- | --- |
| Dependencies | Fresh Python 3.12 environment installed from the lock offline. npm installed 85 packages from its cached lockfile. |
| Backend | 160 passed, 0 failed in 38.12 seconds with external socket connections blocked. A fresh locked environment independently passed 160 in 117.81 seconds. |
| Local database | Disposable SQLite migrated to head. Alembic detected no additional operations. Preview and Uvicorn returned healthy SQLite responses. |
| Frontend | TypeScript and Vite production build passed after explicitly including the entry file for Windows file discovery. No lint script configured. Vite warned about a 710.72 kB minified JS chunk. |
| Browser | Chrome ran C01, C07, C13 and C24, CRM simulation and theme switching. Overview, leads, lead detail, playground, evaluation and system passed heading and overflow checks at 1440, 820 and 390 px. Vite proxied the state request to FastAPI. |
| Regression cases | Tests also cover C27 opt-out, C28 handover, C29 abuse, C34 identity, C35 replay and C36 cap enforcement. |
| [Evaluation](testing/submission/report.md) | 108 mock events across V1, V2 and V3. Each pass matched all 36 labels with 6 Hot, 14 Warm and 16 Cold. No mismatches in annotated extraction, routing, deduplication or safety. No live accuracy or prompt ranking follows from this. |
| Visuals | All five PNGs matched the supplied files byte for byte and decoded in Chrome using README-relative paths. |

## Database and provider evidence

The default without configuration is SQLite. The ordinary backend using the user's private Windows settings selected PostgreSQL. The configured project URL matched the Supabase pooler identity. The application health handler returned OK via SQLAlchemy and psycopg. Read-only inspection found database `postgres`, schema `public`, the expected Alembic head `9a21bc913a71`, all 11 application tables, matching column names and RLS enabled on all 11. This check did not test role permissions or every constraint.

**Persistence scope.** Local writes and retrieval passed. A [prior report](PROVIDER_AND_DATABASE_READINESS.md) records a rolled-back remote test. This pass made no remote writes and did not verify committed lead persistence. Any new remote write test requires explicit approval.

The private settings selected mock, free-only and paid usage disabled. Credentials were present for Groq and three Gemini profiles. [Groq C07](testing/live/c07_groq_v3_1.md) confirmed a Warm example. [C13](testing/live/c13_groq_v3_1.md) exposed a routing issue later corrected in offline replay. [C24](testing/live/c24_groq_v3_1.md) never reached a provider. The earlier readiness report documents Ollama C01. The owner reports Gemini C01, but no standalone result was located. Account eligibility and quotas were not refreshed.

## Deliverable audit

| Item | Status | Evidence |
| --- | --- | --- |
| Public GitHub repository | Approved | Public destination verified. Confirm the published commit against main after push. |
| Workflow diagram | Present and complete | Five original PNGs embedded below and in the README |
| Versioned prompts and schemas | Present and complete | [V1–V3.1 contracts](prompt_pack/README.md) |
| One-page qualification rubric | Present and complete | [Scoring policy](scoring_rubric.md) and [weights](../rubric.json) |
| Evaluation report | Present and complete | [Offline results and historical observations](evaluation_report.md) |
| Mini PRD | Present and complete | [Scope, operator goals, acceptance indicators and risks](mini_prd.md) |
| Three-to-five-minute demo | Present and complete | [Captioned video](Prewise-demo.mp4) decoded to 2,400 frames over 240 seconds. Sampled all 24 scenes. C01 Hot at 0:10, C07 Warm at 0:50, C13 Cold at 1:30 and C24 injection at 2:10. |
| Half-page reflection | Present and complete | [Engineering trade-offs](reflection.md) |
| README and installation | Present and complete | [Root guide](../README.md) |
| Compliance matrix | Present and complete | [Evidence and constraints](COMPLIANCE_MATRIX.md) |

The short written deliverables use Markdown. Pagination depends on the viewer. The video shows the earlier two-pass evaluation screen. The current mock CLI runs three passes.

## Publication checks and limits

The scan covered current tracked and non-ignored candidate files and reachable Git blobs. It checked common credential and connection patterns and exact private credential values without printing them. No matches surfaced. The environment template has blank secret fields. The dataset uses synthetic examples. No dependency tree, database, build output or cache was selected for submission. The largest source asset is the 1.32 MB captioned demo. Pattern checks cannot guarantee absence of every secret. Replace any credential previously disclosed in chat before live use.

After publishing, verify the public README and demo, then submit the repository URL. Deployment needs separate authorization. Keep this unauthenticated single-process demonstration on loopback. Real delivery, calendar integration, distributed coordination and production access controls remain outside the validated scope.

## Architecture gallery

![System architecture from input simulators to operator console and storage](architecture/images/prewise-lead-operations.png)

![Identity matching and qualification through the routing decision](architecture/images/enquiry-to-decision.png)

![Provider selection and validated qualification](architecture/images/qualification-policy.png)

![Error recovery, suppression and review paths](architecture/images/error-recovery-and-human-control.png)

![Core lead operations tables and their relationships](architecture/images/lead-operations-data-model.png)
