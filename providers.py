import json
import os
import re
import time
from pathlib import Path

from domain import BaseLLMProvider, Qualification
from progress import stage
from rules import evidence

env = os.getenv
schema = Qualification.model_json_schema()
cooldown = {}
last = {}


def config():
    p = env("GEMINI_ACTIVE_PROFILE", "1")
    return {
        "groq": (env("GROQ_MODEL"), env("GROQ_API_KEY")),
        "gemini": (
            env("GEMINI_MODEL"),
            env("GEMINI_API_KEY_" + p) if p in ("1", "2", "3") else None,
        ),
        "ollama": (
            env("OLLAMA_MODEL", "qwen3:4b"),
            env("OLLAMA_ENABLED") == "true"
            and re.fullmatch(
                r"http://(localhost|127\.0\.0\.1):\d+",
                env("OLLAMA_BASE_URL", "http://localhost:11434"),
            ),
        ),
    }


def enabled(k):
    return all(config()[k]) and (
        k == "ollama" or k in env("CONFIRMED_FREE_PROVIDERS", "").split(",")
    )


def health():
    return [
        dict(
            name=k,
            configured=all(v),
            model=v[0],
            active=enabled(k) and env("LLM_MODE") == "live",
            state="cooldown"
            if cooldown.get(k, 0) > time.time()
            else last.get(k, "untested"),
            profile=env("GEMINI_ACTIVE_PROFILE", "1") if k == "gemini" else None,
        )
        for k, v in config().items()
    ]


class GroqProvider(BaseLLMProvider):
    def generate(self, prompt, data):
        from groq import Groq

        model, key = config()["groq"]
        r = Groq(api_key=key, timeout=20, max_retries=0).chat.completions.create(
            model=model,
            messages=[
                dict(role="system", content=prompt + json.dumps(schema)),
                dict(role="user", content=data),
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )
        self.tokens = r.usage.total_tokens if r.usage else None
        return r.choices[0].message.content


class GeminiProvider(BaseLLMProvider):
    def generate(self, prompt, data):
        from google import genai

        model, key = config()["gemini"]
        with genai.Client(
            api_key=key,
            http_options={"timeout": 20000, "retry_options": {"attempts": 1}},
        ) as client:
            r = client.models.generate_content(
                model=model,
                contents=data,
                config=dict(
                    system_instruction=prompt,
                    temperature=0,
                    response_mime_type="application/json",
                    response_json_schema=schema,
                ),
            )
            self.tokens = (
                r.usage_metadata.total_token_count if r.usage_metadata else None
            )
            return r.text


class OllamaProvider(BaseLLMProvider):
    def generate(self, prompt, data):
        from ollama import Client

        r = Client(
            host=env("OLLAMA_BASE_URL", "http://localhost:11434"), timeout=90
        ).chat(
            model=config()["ollama"][0],
            messages=[
                dict(role="system", content=prompt),
                dict(role="user", content=data),
            ],
            format=schema,
            options={"temperature": 0},
            think=False,
        )
        self.tokens = (r.eval_count or 0) + (r.prompt_eval_count or 0)
        return r.message.content


def parse(raw, x):
    if not isinstance(raw, str):
        raise ValueError()
    raw = re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", raw.strip())
    q = Qualification.model_validate_json(raw)
    for k, v in q.model_dump().items():
        if isinstance(v, str) and v.casefold() not in x.model_dump_json().casefold():
            raise ValueError()
    q.signals = []
    return q


class ProviderManager:
    def __init__(self, clients=None, only=None):
        self.clients = clients
        self.only = only

    def qualify(self, x, version):
        if self.clients is None and env("LLM_MODE", "mock") == "mock":
            return evidence(x), dict(
                provider="simulated", model="rules-1", prompt=version
            )
        clients = (
            self.clients
            if self.clients is not None
            else {
                k: c()
                for k, c in zip(
                    config(), [GroqProvider, GeminiProvider, OllamaProvider]
                )
                if enabled(k)
                and env("LLM_MODE") == "live"
                and (not self.only or k == self.only)
            }
        )
        prompt = Path("docs/prompt_pack/" + version + ".txt").read_text(encoding="utf8")
        attempts = []
        for k, c in clients.items():
            if cooldown.get(k, 0) > time.time():
                continue
            for i in range(2):
                try:
                    raw = c.generate(
                        prompt
                        + (
                            "\nRepair format. Return a single valid JSON object."
                            if i
                            else ""
                        ),
                        x.model_dump_json(),
                    )
                    q = parse(raw, x)
                    last[k] = "ok"
                    return q, dict(
                        provider=k,
                        model=config().get(k, [k])[0],
                        prompt=version,
                        attempts=attempts,
                        tokens=getattr(c, "tokens", None),
                        profile=env("GEMINI_ACTIVE_PROFILE", "1")
                        if k == "gemini"
                        else None,
                    )
                except Exception as exc:
                    code = getattr(exc, "status_code", None) or getattr(
                        exc, "code", None
                    )
                    kind = (
                        "quota"
                        if code == 429
                        else "timeout"
                        if "timeout" in type(exc).__name__.lower()
                        else "server"
                        if str(code).startswith("5")
                        else "schema"
                        if isinstance(exc, ValueError)
                        else "request"
                    )
                    last[k] = kind
                    attempts.append([k, kind])
                    if kind == "quota":
                        delay = getattr(
                            getattr(exc, "response", None), "headers", {}
                        ).get("retry-after", "")
                        cooldown[k] = time.time() + (
                            max(60, int(delay)) if delay.isdigit() else 86400
                        )
                        break
                    if kind == "request":
                        break
                    if not i:
                        stage("Qualify", True)
                        time.sleep(0.25 * 2**i)
        return None, dict(provider="unavailable", prompt=version, attempts=attempts)
