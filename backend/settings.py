import os
from pathlib import Path
from dotenv import load_dotenv

private = Path(os.getenv("LOCALAPPDATA", Path.home())) / "Prewise" / "providers.env"


def configure():
    load_dotenv(private)
    load_dotenv()


if __name__ == "__main__":
    import secrets
    from dotenv import dotenv_values, set_key

    private.parent.mkdir(exist_ok=True, parents=True)
    existing = dotenv_values(private)
    for key, value in dotenv_values(".env.example").items():
        if key in ("UI_ORIGIN", "VITE_API_URL"):
            continue
        if key == "CRM_INGEST_TOKEN" and not existing.get(key):
            value = secrets.token_urlsafe(48)
        if (
            key not in existing
            or (not existing[key] and value)
            or key
            in ("FREE_ONLY_MODE", "ALLOW_PAID_API_USAGE", "LLM_MODE", "OLLAMA_ENABLED")
        ):
            set_key(private, key, value, quote_mode="never")
    print("Private configuration updated. No secrets printed.")
