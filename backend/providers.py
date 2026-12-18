import json
import os
import re
import time
from email.utils import parsedate_to_datetime
from pathlib import Path

from backend.domain import BaseLLMProvider, Qualification
from backend.progress import stage
from backend.rules import evidence

env = os.getenv
schema = Qualification.model_json_schema()
cooldown = {}
last = {}


class ProviderExecutionError(RuntimeError):
    """Sanitized provider failure metadata for the persisted workflow audit."""

    def __init__(self, metadata):
        super().__init__("Live provider execution failed")
        self.metadata = metadata


def config(profile=None):
    p = str(profile or env("GEMINI_ACTIVE_PROFILE", "1"))
    return {
        "groq": (env("GROQ_MODEL") or "openai/gpt-oss-20b", env("GROQ_API_KEY")),
        "gemini": (
            env(f"GEMINI_MODEL_{p}") or env("GEMINI_MODEL") or "gemini-3.6-flash",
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


def enabled(k, profile=None):
    values = config(profile) if k == "gemini" else config()
    return all(values[k]) and (
        k == "ollama"
        or (
            env("FREE_ONLY_MODE", "true") == "true"
            and env("ALLOW_PAID_API_USAGE", "false") == "false"
            and approval(k, profile=profile)
            in env("CONFIRMED_FREE_PROVIDERS", "").split(",")
            and (
                k != "gemini"
                or profile in (None, 1, "1")
                or env(f"GEMINI_PROFILE_{profile}_INDEPENDENT_PROJECT", "false")
                == "true"
            )
        )
    )


def approval(k, profile=None):
    selected = str(profile or env("GEMINI_ACTIVE_PROFILE", "1"))
    profile_part = selected + ":" if k == "gemini" else ""
    return k + ":" + profile_part + str(config(selected if k == "gemini" else None)[k][0])


def profiles():
    return [
        dict(
            id=str(i),
            name=env(f"GEMINI_PROFILE_{i}_NAME") or f"Google AI Studio Profile {i}",
            configured=bool(env(f"GEMINI_API_KEY_{i}")),
            model=config(i)["gemini"][0],
            eligible=enabled("gemini", i),
            active=str(i) == env("GEMINI_ACTIVE_PROFILE", "1"),
        )
        for i in range(1, 4)
    ]


def classify(exc):
    code = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    message = (str(exc) + " " + type(exc).__name__).lower()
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
    if isinstance(exc, (TimeoutError, ConnectionError, OSError)) or any(
        word in message
        for word in (
            "apiconnectionerror",
            "connecterror",
            "connection refused",
            "connection reset",
            "name or service not known",
            "temporary failure in name resolution",
            "dns resolution",
            "network is unreachable",
            "tls handshake",
            "ssl error",
            "read timeout",
            "connect timeout",
        )
    ):
        return "connectivity"
    if str(code).startswith("5"):
        return "server"
    if isinstance(exc, (ValueError, json.JSONDecodeError)) or type(exc).__name__ == "ValidationError":
        return "schema"
    return "application"


def health():
    result = []
    chain = [("groq", None)] + [("gemini", str(i)) for i in (1, 2, 3)] + [("ollama", None)]
    for provider, profile in chain:
        values = config(profile) if profile else config()
        key = f"{provider}:{profile}" if profile else provider
        result.append(
            dict(
                name=provider,
                configured=all(values[provider]),
                model=values[provider][0],
                active=enabled(provider, profile) and env("LLM_MODE", "live") == "live",
                state="cooldown"
                if cooldown.get(key, 0) > time.time()
                else last.get(key, "untested"),
                profile=profile,
            )
        )
    return result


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
        self.input_tokens = r.usage.prompt_tokens if r.usage else None
        self.output_tokens = r.usage.completion_tokens if r.usage else None
        if (
            getattr(r.choices[0].message, "refusal", None)
            or getattr(r.choices[0], "finish_reason", None) == "content_filter"
        ):
            raise ValueError("safety refusal")
        return r.choices[0].message.content


class GeminiProvider(BaseLLMProvider):
    def __init__(self, profile=None):
        self.profile = str(profile or env("GEMINI_ACTIVE_PROFILE", "1"))

    def generate(self, prompt, data):
        from google import genai

        model, key = config(self.profile)["gemini"]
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
            self.input_tokens = (
                r.usage_metadata.prompt_token_count if r.usage_metadata else None
            )
            self.output_tokens = (
                r.usage_metadata.candidates_token_count if r.usage_metadata else None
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
        self.input_tokens = r.prompt_eval_count
        self.output_tokens = r.eval_count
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
        self.results = {}

    def qualify(self, x, version):
        cache_key = (x.source, x.event_id, version)
        if cache_key in self.results:
            q, meta = self.results[cache_key]
            return q.model_copy(deep=True) if q is not None else None, dict(meta)
        if self.clients is None and env("LLM_MODE", "live") == "mock":
            if version in GROUNDED_VERSIONS:
                from backend.qualification_v3 import ground

                return ground(evidence(x), x, simulated=True), dict(
                    provider="simulated", model="rules-3", prompt=version
                )
            return evidence(x), dict(
                provider="simulated", model="rules-1", prompt=version
            )
        clients = self.clients if self.clients is not None else self._live_clients()
        prompt = prompt_text(version)
        attempts = []
        for k, c in clients.items():
            if cooldown.get(k, 0) > time.time():
                attempts.append(
                    dict(provider=k.split(":", 1)[0], profile=k.split(":", 1)[1] if ":" in k else None, status="skipped_cooldown")
                )
                continue
            started = time.perf_counter()
            try:
                # Consent is intake metadata, never qualification prompt content.
                raw = c.generate(prompt, x.model_dump_json(exclude={"consent"}))
            except Exception as exc:
                kind = classify(exc)
                if kind == "application":
                    attempts.append(
                        self._attempt(
                            k,
                            kind,
                            latency_ms=round((time.perf_counter() - started) * 1000),
                        )
                    )
                    raise ProviderExecutionError(
                        dict(
                            provider="unavailable",
                            prompt=version,
                            attempts=attempts,
                            mode="live",
                        )
                    ) from None
                last[k] = kind
                attempts.append(
                    self._attempt(k, kind, latency_ms=round((time.perf_counter() - started) * 1000))
                )
                self._cooldown(k, kind, exc)
                if kind == "safety":
                    return None, dict(provider="unavailable", prompt=version, attempts=attempts)
                # Additional Gemini profiles enter this chain only when they are
                # explicitly confirmed as independent free projects. Gemini
                # limits otherwise share project quota, so enabled() excludes
                # unverified profiles before any inference can reach them.
                continue
            latency_ms = round((time.perf_counter() - started) * 1000)
            c.latency_ms = latency_ms

            try:
                audit = {}
                q = parse(raw, x, version, audit=audit)
            except Exception as exc:
                kind = classify(exc)
                if kind != "schema":
                    attempts.append(self._attempt(k, kind, latency_ms=latency_ms))
                    raise ProviderExecutionError(
                        dict(
                            provider="unavailable",
                            prompt=version,
                            attempts=attempts,
                            mode="live",
                        )
                    ) from None
                last[k] = kind
                attempts.append(self._attempt(k, kind, latency_ms=latency_ms))
                continue

            last[k] = "ok"
            profile = k.split(":", 1)[1] if k.startswith("gemini:") else (
                env("GEMINI_ACTIVE_PROFILE", "1") if k == "gemini" else None
            )
            provider = "gemini" if k.startswith("gemini:") else k
            model = config(profile if provider == "gemini" else None).get(provider, [provider])[0]
            meta = dict(
                raw_confidence=audit["raw_confidence"],
                adjusted_confidence=q.confidence,
                provider=provider,
                model=model,
                prompt=version,
                attempts=attempts,
                tokens=getattr(c, "tokens", None),
                total_tokens=getattr(c, "tokens", None),
                input_tokens=getattr(c, "input_tokens", None),
                output_tokens=getattr(c, "output_tokens", None),
                profile=profile,
                latency_ms=latency_ms,
                mode="live",
            )
            self.results[cache_key] = (q.model_copy(deep=True), dict(meta))
            return q, meta
        meta = dict(provider="unavailable", prompt=version, attempts=attempts, mode="live")
        self.results[cache_key] = (None, dict(meta))
        return None, meta

    def _live_clients(self):
        if env("LLM_MODE", "live") != "live":
            return {}
        candidates = []
        if enabled("groq"):
            candidates.append(("groq", GroqProvider))
        for profile in (1, 2, 3):
            if enabled("gemini", profile):
                candidates.append((f"gemini:{profile}", lambda p=profile: GeminiProvider(p)))
        if enabled("ollama"):
            candidates.append(("ollama", OllamaProvider))
        if self.only:
            candidates = [
                item for item in candidates
                if item[0] == self.only or item[0].split(":", 1)[0] == self.only
            ]
            if self.only == "gemini":
                active = str(env("GEMINI_ACTIVE_PROFILE", "1"))
                candidates = [item for item in candidates if item[0] == f"gemini:{active}"]
        return {key: factory() for key, factory in candidates}

    @staticmethod
    def _attempt(key, kind, latency_ms=None):
        provider, separator, profile = key.partition(":")
        model = config(profile if provider == "gemini" else None).get(provider, [provider])[0]
        result = dict(provider=provider, profile=profile if separator else None, model=model, failure=kind)
        if latency_ms is not None:
            result["latency_ms"] = latency_ms
        return result

    @staticmethod
    def _cooldown(key, kind, exc):
        headers = getattr(getattr(exc, "response", None), "headers", {})
        delay = headers.get("retry-after", "")
        if kind in ("quota", "rate_limit"):
            try:
                seconds = max(60, int(delay))
            except (TypeError, ValueError):
                try:
                    seconds = max(60, int(parsedate_to_datetime(delay).timestamp() - time.time()))
                except (TypeError, ValueError, OverflowError):
                    seconds = 86400
        elif kind in ("connectivity", "timeout", "server"):
            seconds = 120
        else:
            seconds = 3600
        cooldown[key] = time.time() + seconds
