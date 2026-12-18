"""Local preview. Hosted inference requires --live and approved provider settings."""

import os
from pathlib import Path

import sys
from dotenv import load_dotenv

local = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Prewise" / "providers.env"
load_dotenv(local)
os.environ["LLM_MODE"] = "live" if "--live" in sys.argv else "mock"
os.environ["DATABASE_URL"] = (
    "sqlite:///prewise-live.db" if "--live" in sys.argv else "sqlite:///prewise.db"
)
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api import app
from backend.providers import enabled, config

if "--live" in sys.argv and not any(enabled(k) for k in config()):
    raise SystemExit(
        "No eligible provider. Check providers.env and confirmed free access."
    )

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

    command.upgrade(Config("alembic.ini"), "head")
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8011 if "--live" in sys.argv else 8010,
        access_log=False,
    )
