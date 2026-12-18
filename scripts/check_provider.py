"""Explicit connectivity test. Sends exactly one synthetic event, no fallback."""

import argparse
import time
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv(
    Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Prewise" / "providers.env"
)

from backend.domain import LeadInput
from backend.providers import GeminiProvider, GroqProvider, OllamaProvider, enabled, env, parse

adapters = dict(groq=GroqProvider, gemini=GeminiProvider, ollama=OllamaProvider)
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("provider", choices=adapters)
    parser.add_argument("--approve", action="store_true")
    args = parser.parse_args()
    print("One synthetic request to", args.provider)
    if not args.approve:
        parser.exit()
    if not enabled(args.provider) or env("LLM_MODE") != "live":
        parser.error("Provider disabled")
    x = LeadInput(
        source="website",
        event_id="check",
        enquiry="I am the owner. Need SEO next week.",
        email="check@example.com",
    )
    client = adapters[args.provider]()
    start = time.perf_counter()
    try:
        raw = client.generate(
            Path("docs/prompt_pack/v2.txt").read_text(encoding="utf8"),
            x.model_dump_json(),
        )
        q = parse(raw, x)
    except Exception as exc:
        parser.exit(1, "Check failed: " + type(exc).__name__ + "\n")
    print(
        "Validated",
        q.need,
        "seconds",
        round(time.perf_counter() - start, 2),
        "tokens",
        client.tokens,
    )
