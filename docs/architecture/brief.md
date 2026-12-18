# Architecture guide

The [README](../../README.md) embeds the current Prewise operations architecture. Open [the interactive Archify HTML](prewise-agentic-lead-operations.html), [editable source](prewise-agentic-lead-operations.archify.json), [SVG](prewise-agentic-lead-operations.svg) or [PNG](prewise-agentic-lead-operations.png). The evidence is pinned to the source commit in the Archify metadata.

| Existing view | What to trace |
| --- | --- |
| [System](system.html) | The console calls FastAPI. Simulators and token-protected CRM intake share the same processing path. Vendor adapters remain future work. |
| [Workflow](workflow.html) | The receipt survives a later processing rollback. A repeated event key can return its original result. |
| [Qualification](providers.html) | Mock rules run by default. Explicitly enabled providers return structured fields for validation. The backend controls routing. |
| [Data model](schema.html) | The current eleven tables include qualification snapshots, follow-up history and integration state. The [earlier diagram](entities.html) shows the original subset. |
| [Recovery](recovery.html) | A pending receipt, a failed qualification and a suppressed delivery require different operator actions. |

See [workflow code](../../backend/workflow.py) for decision precedence and the [model definitions](../../backend/db.py) for current constraints.
