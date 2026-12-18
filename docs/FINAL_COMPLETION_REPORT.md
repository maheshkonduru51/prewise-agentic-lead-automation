# Prewise Digital | Submission readiness

[Public source repository](https://github.com/maheshkonduru51/prewise-agentic-lead-automation) · Branch `main` · Local demonstration only

[Installation and tour](../README.md) · [Compliance matrix](COMPLIANCE_MATRIX.md)

## What changed

| Directory | Contents |
| --- | --- |
| [frontend](../frontend/) | Vite project, source, lockfile and TypeScript configuration |
| [backend](../backend/) | FastAPI, workflow, providers, models, validation and locked Python dependencies |
| [database](../database/) | Migration history and SQL snapshot |
| [tests](../tests/) | Backend unit and integration tests plus frontend browser acceptance |
| [scripts](../scripts/) | Preview, evaluation, comparison, demo and verification entry points |
| [docs](./) and [prompts](../prompts/) | Guides, evidence, diagrams and versioned qualification prompts |

The shared dataset, scoring policy, Alembic configuration and environment template stay at the root. Existing ignored dependencies, caches, databases and old build output stayed in place. Reinstall frontend dependencies from the lockfile. The application has no deployment manifest.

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

The default without configuration is SQLite. The backend selected PostgreSQL when supplied with the private database configuration. The configured project URL matched the Supabase pooler identity. The application health handler returned OK via SQLAlchemy and psycopg. Read-only inspection found database `postgres`, schema `public`, the expected Alembic head `9a21bc913a71`, all 11 application tables, matching column names and RLS enabled on all 11. This check did not test role permissions or every constraint.

**Persistence scope.** Local writes and retrieval passed. A [prior report](PROVIDER_AND_DATABASE_READINESS.md) records a rolled-back remote test. This pass made no remote writes and did not verify committed lead persistence. Any new remote write test requires explicit approval.

The private settings selected mock, free-only and paid usage disabled. Credentials were present for Groq and three Gemini profiles. [Groq C07](testing/live/c07_groq_v3_1.md) confirmed a Warm example. [C13](testing/live/c13_groq_v3_1.md) exposed a routing issue later corrected in offline replay. [C24](testing/live/c24_groq_v3_1.md) never reached a provider. The earlier readiness report documents Ollama C01. A Gemini C01 run was reported separately. The repository has no standalone result to verify it. Account eligibility and quotas were not refreshed.

## Deliverable audit

| Item | Status | Evidence |
| --- | --- | --- |
| Public GitHub repository | Published | The main branch includes the source, evidence and demo. |
| Workflow diagram | Present and complete | Five original PNGs embedded below and in the README |
| Versioned prompts and schemas | Present and complete | [V1–V3.1 contracts](prompt_pack/README.md) |
| One-page qualification rubric | Present and complete | [Scoring policy](scoring_rubric.md) and [weights](../rubric.json) |
| Evaluation report | Present and complete | [Offline results and historical observations](evaluation_report.md) |
| Mini PRD | Present and complete | [Scope, operator goals, acceptance indicators and risks](mini_prd.md) |
| Three-to-five-minute demo | Present and complete | [4:04 walkthrough](Prewise-demo.mp4) with captions, four cases and the three-pass evaluation. See [chapters](demo.md). |
| Half-page reflection | Present and complete | [Engineering trade-offs](reflection.md) |
| README and installation | Present and complete | [Root guide](../README.md) |
| Compliance matrix | Present and complete | [Evidence and constraints](COMPLIANCE_MATRIX.md) |

The short written deliverables use Markdown. Pagination depends on the viewer.

## Publication checks and limits

The scan covered current tracked and non-ignored candidate files and reachable Git blobs. It checked common credential and connection patterns and exact private credential values without printing them. No matches surfaced. The environment template has blank secret fields. The dataset uses synthetic examples. No dependency tree, database, build output or cache was selected for submission. Pattern checks cannot guarantee absence of every secret.

Keep this unauthenticated single-process demonstration on loopback. Real delivery, calendar integration, distributed coordination and production access controls remain outside the validated scope.

## Architecture

The [README](../README.md#system-architecture) embeds the five original images. The [architecture guide](architecture/brief.md) links to the underlying diagrams.
