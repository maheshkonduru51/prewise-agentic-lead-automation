# Prewise — incoming enquiry and submission readiness

## Current implementation

- The existing React, FastAPI, Pydantic, SQLAlchemy, Alembic and Supabase project remains intact. Normal `scripts.preview` runtime is LIVE against the private Supabase database; tests explicitly isolate to mock mode and SQLite.
- **Incoming Enquiries** presents four separate synthetic intake records in the requested sequence. The source buttons are Website, Instagram and CRM; the dropdown labels contain only short ID and source. The original C01–C36 labelled benchmark remains separate.
- Each completed workflow creates an `evaluation_results` record in the same transaction as the event result. State reads include historical C01, C07, C13 and C24 records when present, and distinguish them from aggregate benchmark reports.
- The Leads table has Review state, an In Review filter and lead-detail links. Closing an open review records resolution and an operator activity with the database timestamp.
- System → Real source connections explains server-side configuration and reports Not configured, Configuration incomplete, Configured, or Connected only after an authenticated, non-simulated event. Website requests require a server token and consent; Meta webhooks require verification and HMAC; CRM supports authenticated inbound events only. No external credentials were supplied for these sources.
- External customer messages and consultation/calendar bookings remain simulated. The application binds to loopback. No new live inference was executed for this implementation.

## Recording queue

| Order | Visible case | Source | Expected scenario retained server-side |
|---:|---|---|---|
| 1 | C01 · website | Website | Warm: SEO need, budget and timeline missing |
| 2 | C02 · instagram | Instagram | Cold: “Just browsing” |
| 3 | C03 · website | Website | Hot: need, decision-maker, budget, urgent timeline |
| 4 | C04 · crm | CRM | Sensitive/human review before inference |

Expected labels are omitted from the incoming state payload and user/model input. `docs/demo.md` gives the manual 3–5 minute sequence. The owner must run each case once and show the actual result; no route is forced.

## Verification performed

| Check | Result |
|---|---|
| Full Python test suite | 168 passed, 0 failed |
| Browser acceptance | Four recording cases, six application pages, 1440/820/390 px checks passed |
| TypeScript check | Passed with `tsc --noEmit` |
| Vite production build | Passed; Vite reports the existing large JavaScript chunk advisory (~719 kB minified) |
| New queue and evaluation persistence | Passed; expected labels omitted from operational API; an execution record stores with the workflow; C04 reviewed with provider `rules` |
| Website authentication/consent and Instagram webhook signature tests | Passed |
| Live inference during this task | None |
| Supabase writes during this task | None |
| External messages or bookings | None |
| Archify architecture | Validated and delivered; showcase gates passed, responsive browser captures passed, dark desktop image visually inspected |

Earlier PostgreSQL readiness work documented read-only health, schema, RLS and migration checks, a rolled-back synthetic insert/read test, and four previously approved synthetic demonstration records. This task uses the existing `evaluation_results` table and introduces no schema migration. Recheck the running app health after its required code reload; do not run a migration or new live test as part of screen recording setup.

## Assignment evidence and limits

The [compliance matrix](COMPLIANCE_MATRIX.md) compares each assignment requirement with implementation and test evidence. The unchanged 36-case dataset meets the listed category minimums: 6 Hot, 6 Warm, 5 Cold, 6 Ambiguous, 3 Duplicate, 6 Sensitive and 4 Noisy. The 36-case V1/V2/V3 results are offline deterministic regression checks, not LLM accuracy. Individual historical provider tests are not a representative benchmark; cost per lead and independently measured production accuracy remain unavailable. No website, Meta or external CRM account was configured or falsely marked connected.

The existing preview video has been preserved at [archive/Prewise-demo-previous-preview.mp4](archive/Prewise-demo-previous-preview.mp4). **Final user-recorded demonstration video: pending upload.** The real owner recording should be saved as `docs/Prewise-demo.mp4` after manual execution.

## Application and publication

- Application: [http://127.0.0.1:8011/](http://127.0.0.1:8011/)
- Health: [http://127.0.0.1:8011/health](http://127.0.0.1:8011/health)
- README: [../README.md](../README.md)
- Architecture: [Interactive Archify diagram](architecture/prewise-agentic-lead-operations.html) · [PNG](architecture/prewise-agentic-lead-operations.png) · [SVG](architecture/prewise-agentic-lead-operations.svg) · [editable source](architecture/prewise-agentic-lead-operations.archify.json)
- Git branch: `main`
- GitHub publication: final reviewed changes are being pushed to the existing `main` branch; the published SHA will be included in the completion message.
- Post-restart health: `ok`; Supabase PostgreSQL connected; application mode `live`; four recording cases available; no test run was initiated.

Keep the app local and do not open provider credential/account settings while recording. Exact manual click steps are in [demo.md](demo.md).

## Final intake expansion and reset

The new queue contains 33 synthetic cases with 6 Hot, 6 Warm, 6 Cold, 5 ambiguous, 3 duplicate, 4 sensitive and 3 noisy examples. C01–C04 retain the requested order. Expected labels remain server side.

A verified private backup outside Git preceded the transactional reset of 7 synthetic leads, 10 events, 37 activities, 2 reviews, 10 audit records, 10 qualifications, 5 follow-ups, 5 outbox rows, 3 integration references and 1 evaluation. No schema or benchmark definitions were removed.

The final [Archify source](architecture/prewise-agentic-lead-operations.archify.json), [PNG](architecture/prewise-agentic-lead-operations.png) and [SVG](architecture/prewise-agentic-lead-operations.svg) show the live provider order and Supabase. The supplied PNG informed the styling. The requested reference WebP was absent.
