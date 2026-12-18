# Database selection and migrations

[SQLAlchemy models](../backend/db.py) · [Revision history](migrations/versions/) · [PostgreSQL snapshot](schema/postgres.sql)

Run commands from the project root with the virtual environment active. The backend reads process variables first, then the private Windows provider file and dotenv settings. Empty or missing `DATABASE_URL` selects SQLite in `prewise.db`. The local mock preview explicitly selects that file. The ordinary FastAPI server uses the configured database even in mock mode. Check `/health` for the selected dialect before submitting an event.

### Local setup

```powershell
$env:LLM_MODE="mock"
$env:DATABASE_URL="sqlite:///prewise.db"
python -m alembic upgrade head
python -m alembic check
```

The [root configuration](../alembic.ini) locates the scripts under `database/migrations`. The chain runs from `097159feb498` through `261775d35283` to `9a21bc913a71`. Use Alembic for upgrades. The exported SQL represents a fresh PostgreSQL schema and must not be applied on top of an existing installation.

### Remote database

Only the backend needs the private PostgreSQL URI. The Supabase project URL alone cannot select storage. Verify the project, TLS, role and backup before authorizing any migration. Do not run the evaluation, ingest fixtures or run `scripts.verify_postgres` against a read-only target. The latter issues an insert before rolling back. See [readiness evidence](../docs/FINAL_COMPLETION_REPORT.md).
