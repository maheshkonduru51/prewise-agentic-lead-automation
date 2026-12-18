import json
import os
import re
import time
from pathlib import Path

from backend.domain import BaseLLMProvider, Qualification
from backend.progress import stage
from backend.rules import evidence

env = os.getenv
schema = Qualification.model_json_schema()
cooldown = {}
last = {}


def config():
    p = env("GEMINI_ACTIVE_PROFILE", "1")
    return {
        "groq": (env("GROQ_MODEL") or "openai/gpt-oss-20b", env("GROQ_API_KEY")),
        "gemini": (
            env("GEMINI_MODEL") or "gemini-3.6-flash",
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
        k == "ollama"
        or (
            env("FREE_ONLY_MODE", "true") == "true"
            and env("ALLOW_PAID_API_USAGE", "false") == "false"
            and approval(k) in env("CONFIRMED_FREE_PROVIDERS", "").split(",")
        )
    )


def approval(k):
    profile = env("GEMINI_ACTIVE_PROFILE", "1") + ":" if k == "gemini" else ""
    return k + ":" + profile + str(config()[k][0])


def profiles():
    return [
        dict(
            id=str(i),
            name=env(f"GEMINI_PROFILE_{i}_NAME") or f"Google AI Studio Profile {i}",
            configured=bool(env(f"GEMINI_API_KEY_{i}")),
        )
        for i in range(1, 4)
    ]


def classify(exc):
    code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    message = str(exc).lower()
    if any(
        s in message for s in ("safety", "refusal", "content_filter", "blocked content")
    ):
        return "safety"
    if code == 429:
        return "quota" if "quota" in message or "daily" in message else "rate_limit"
    if code in (401, 403):
        return "authentication"
    if code == 404 or "model_not_found" in message:
        return "model_unavailable"
    if code in (408, 504) or "timeout" in type(exc).__name__.lower():
        return "timeout"
    if str(code).startswith("5"):
        return "server"
    if isinstance(exc, ValueError):
        return "schema"
    return "request"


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


GROUNDED_VERSIONS = ("v3", "v3_1")


def prompt_text(version):
    if version not in ("v1", "v2", *GROUNDED_VERSIONS):
        raise ValueError("Unsupported qualification prompt")
    path = (
        Path(f"prompts/qualification/{version}.md")
        if version in GROUNDED_VERSIONS
        else Path(f"docs/prompt_pack/{version}.txt")
    )
    return path.read_text(encoding="utf8")


def groq_system(prompt):
    if prompt.startswith("# Qualification Prompt V3.1"):
        # Discard display titles only. Keep all validation constraints.
        def compact(obj):
            if isinstance(obj, list):
                return [compact(i) for i in obj]
            if isinstance(obj, dict):
                return {k: compact(v) for k, v in obj.items() if k != "title"}
            return obj

        return prompt + json.dumps(compact(schema), separators=(",", ":"))
    return prompt + json.dumps(schema)


class GroqProvider(BaseLLMProvider):
    def generate(self, prompt, data):
        from groq import Groq

        model, key = config()["groq"]
        r = Groq(api_key=key, timeout=20, max_retries=0).chat.completions.create(
            model=model,
            messages=[
                dict(role="system", content=groq_system(prompt)),
                dict(role="user", content=data),
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )
        self.tokens = r.usage.total_tokens if r.usage else None
        if (
            getattr(r.choices[0].message, "refusal", None)
            or getattr(r.choices[0], "finish_reason", None) == "content_filter"
        ):
            raise ValueError("safety refusal")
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
            if getattr(
                getattr(r, "prompt_feedback", None), "block_reason", None
            ) or any(
                "SAFETY" in str(getattr(c, "finish_reason", ""))
                for c in getattr(r, "candidates", []) or []
            ):
                raise ValueError("safety refusal")
            return r.text


class OllamaProvider(BaseLLMProvider):
    def generate(self, prompt, data):
        from ollama import Client

        # Small local models often omit optional properties. Require explicit nulls.
        local_schema = dict(schema, required=list(schema["properties"]))
        prompt += (
            "\nReturn all fields. Read the enquiry and the form fields together. "
            "Copy verbatim name, email and phone. Company and industry are null unless explicit. "
            "need = service requested (for example SEO). budget = amount with currency. "
            "currency = currency symbol or code. timeline = when the customer wants to start. "
            "authority = buyer role (for example founder). location = explicit place. "
            "Use JSON null for unavailable facts. Estimate confidence from 0 to 1. "
            "No commentary or reasoning."
        )

        r = Client(
            host=env("OLLAMA_BASE_URL", "http://localhost:11434"), timeout=90
        ).chat(
            model=config()["ollama"][0],
            messages=[
                dict(role="system", content=prompt),
                dict(role="user", content=data),
            ],
            format=local_schema,
            options={"temperature": 0, "num_ctx": int(env("OLLAMA_NUM_CTX", "4096"))},
            think=False,
        )
        self.tokens = (r.eval_count or 0) + (r.prompt_eval_count or 0)
        return r.message.content


def parse(raw, x, version="v2", *, audit=None):
    if not isinstance(raw, str):
        raise ValueError()
    raw = re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", raw.strip())
    q = Qualification.model_validate_json(raw)
    if audit is not None:
        audit["raw_confidence"] = q.confidence
    if version in GROUNDED_VERSIONS:
        from backend.qualification_v3 import ground

        return ground(q, x)
    # Older prompts never requested V3 authority fields.
    q.decision_maker = q.decision_maker_role = q.decision_maker_evidence = None
    evidence_text = " ".join(
        v for v in (x.name, x.email, x.phone, x.enquiry) if v
    ).casefold()
    for k, v in q.model_dump().items():
        if isinstance(v, str) and v.casefold() not in evidence_text:
            raise ValueError()
    if q.authority and ("@" in q.authority or any(c.isdigit() for c in q.authority)):
        raise ValueError("Invalid authority")
    if any(
        isinstance(v, str) and v.lower() in ("null", "unknown", "none")
        for v in q.model_dump().values()
    ):
        raise ValueError("Invalid placeholder")
    q.signals = []
    return q


class ProviderManager:
    def __init__(self, clients=None, only=None):
        self.clients = clients
        self.only = only

    def qualify(self, x, version):
        if self.clients is None and env("LLM_MODE", "mock") == "mock":
            if version in GROUNDED_VERSIONS:
                from backend.qualification_v3 import ground

                return ground(evidence(x), x, simulated=True), dict(
                    provider="simulated", model="rules-3", prompt=version
                )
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
        prompt = prompt_text(version)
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
                    audit = {}
                    q = parse(raw, x, version, audit=audit)
                    last[k] = "ok"
                    return q, dict(
                        raw_confidence=audit["raw_confidence"],
                        adjusted_confidence=q.confidence,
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
                    kind = classify(exc)
                    last[k] = kind
                    attempts.append([k, kind])
                    if kind == "safety":
                        return None, dict(
                            provider="unavailable", prompt=version, attempts=attempts
                        )
                    if kind in ("quota", "rate_limit"):
                        delay = getattr(
                            getattr(exc, "response", None), "headers", {}
                        ).get("retry-after", "")
                        cooldown[k] = time.time() + (
                            max(60, int(delay)) if delay.isdigit() else 86400
                        )
                        break
                    if kind in ("request", "authentication", "model_unavailable"):
                        break
                    if not i:
                        stage("Qualify", True)
                        time.sleep(0.25 * 2**i)
        return None, dict(provider="unavailable", prompt=version, attempts=attempts)
