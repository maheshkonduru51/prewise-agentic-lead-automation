"""Run the normal LIVE console, or opt in to the isolated offline preview with --mock."""

import os
from pathlib import Path

import sys
from dotenv import load_dotenv

local = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Prewise" / "providers.env"
load_dotenv(local)
offline = "--mock" in sys.argv
if offline and "--live" in sys.argv:
    raise SystemExit("Choose either --mock or --live, not both.")
if offline:
    os.environ["LLM_MODE"] = "mock"
    os.environ["DATABASE_URL"] = "sqlite:///prewise.db"
else:
    # A normal launch is LIVE even if an old shell or project dotenv says mock.
    os.environ["LLM_MODE"] = "live"
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api import app
from backend.providers import enabled, health as provider_health
from backend.db import engine

if not offline and not any(p["active"] for p in provider_health()):
    raise SystemExit(
        "No eligible LIVE provider. Check the private free-use allowlist, provider configuration and local Ollama service."
    )
if not offline and engine.dialect.name == "sqlite":
    raise SystemExit("LIVE mode requires the configured Supabase PostgreSQL database.")

if not Path("frontend/dist/index.html").exists():
    raise SystemExit("Run npm --prefix frontend run build first.")
app.mount("/assets", StaticFiles(directory="frontend/dist/assets"), name="assets")


@app.get("/", include_in_schema=False)
@app.get("/leads", include_in_schema=False)
@app.get("/leads/{lead_id:int}", include_in_schema=False)
@app.get("/play", include_in_schema=False)
@app.get("/system", include_in_schema=False)
@app.get("/evaluation", include_in_schema=False)
def shell():
    return FileResponse("frontend/dist/index.html")


if __name__ == "__main__":
    import uvicorn
    from alembic import command
    from alembic.config import Config

    if not offline:
        # Read-only drift check. Migrations are applied only as an explicit operator action.
        command.check(Config("alembic.ini"))
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8010 if offline else 8011,
        access_log=False,
    )
