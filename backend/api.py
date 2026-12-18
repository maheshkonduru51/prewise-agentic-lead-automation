import json
import hashlib
import hmac
import os
import time
from collections import Counter
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from starlette.concurrency import run_in_threadpool
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.db import (
    Activity,
    Audit,
    Error,
    Evaluation,
    Lead,
    Outbox,
    Receipt,
    Review,
    Session,
    engine,
)
from backend.domain import (
    CRM,
    Instagram,
    SimulatedCRM,
    SimulatedInstagram,
    SimulatedWebsite,
    Website,
    edges,
)
from backend.recording_cases import public_recording_queue
import secrets
from backend.progress import request_id, stage, states
from backend.providers import health as provider_health
from backend.providers import profiles
from backend.coordination import lease
from backend.workflow import dispatch, ingest, lock, move, register_stop, ensure_review
from backend.operator_auth import auth_request, login, production, verify_operator

if os.getenv("VERCEL") == "1" and not os.getenv("UI_ORIGIN"):
    host = (os.getenv("VERCEL_PROJECT_PRODUCTION_URL") if os.getenv("VERCEL_ENV") == "production" else None) or os.getenv("VERCEL_URL")
    if host:
        os.environ["UI_ORIGIN"] = "https://" + host

if production():
    origin = os.getenv("UI_ORIGIN", "")
    parsed_origin = urlparse(origin)
    if (parsed_origin.scheme != "https" or not parsed_origin.hostname or
        parsed_origin.path or parsed_origin.query or parsed_origin.fragment or
        parsed_origin.username or "*" in origin):
        raise RuntimeError("Production requires one exact HTTPS UI_ORIGIN")
    if os.getenv("FREE_ONLY_MODE", "").lower() != "true" or os.getenv("ALLOW_PAID_API_USAGE", "").lower() != "false":
        raise RuntimeError("Production requires free-only mode and paid API usage disabled")

app = FastAPI(title="Prewise Digital", docs_url=None if production() else "/docs",
              redoc_url=None if production() else "/redoc",
              openapi_url=None if production() else "/openapi.json")


@app.post("/auth/login")
def operator_login(data: dict):
    email, password = data.get("email"), data.get("password")
    if not isinstance(email, str) or not isinstance(password, str) or len(email) > 254 or len(password) > 1024:
        raise HTTPException(422, "Invalid login")
    return login(email, password)


@app.post("/auth/logout")
def operator_logout(request: Request):
    authorization = request.headers.get("authorization", "")
    token = authorization[7:] if authorization.startswith("Bearer ") else ""
    verify_operator(token)
    auth_request("POST", "logout?scope=local", token=token)
    return {"status": "signed out"}


def website_allowed_origins():
    return [
        value.strip().rstrip("/")
        for value in os.getenv("WEBSITE_ALLOWED_ORIGINS", "").split(",")
        if value.strip()
    ]




# Operator setup stores nonsecret metadata privately. Credentials remain in the
# server's private provider environment file and never appear in API responses.
from backend.settings import private
from dotenv import set_key

_SETUP_FIELDS = {
    "website": {"name", "domain", "form_name", "endpoint", "auth", "origins", "success_url"},
    "instagram": {"app_id", "business_id", "page_id", "callback", "permissions"},
    "crm": {"name", "base_url", "auth", "webhook_url", "record_mapping", "field_mapping"},
}
_SETUP_SECRETS = {
    "website": {"token": "WEBSITE_INGEST_TOKEN"},
    "instagram": {"app_secret": "META_APP_SECRET", "access_token": "META_ACCESS_TOKEN", "verify_token": "META_VERIFY_TOKEN"},
    "crm": {"token": "CRM_INGEST_TOKEN"},
}

@app.get("/api/v1/source-setup/{source}")
def get_source_setup(source: str):
    if source not in _SETUP_FIELDS:
        raise HTTPException(404, "Unknown source")
    path = private.parent / "source-setup.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {"fields": data.get(source, {}), "secrets_configured": {
        key: bool(os.getenv(env)) for key, env in _SETUP_SECRETS[source].items()
    }}

@app.post("/api/v1/source-setup/{source}")
def save_source_setup(source: str, data: dict):
    if source not in _SETUP_FIELDS:
        raise HTTPException(404, "Unknown source")
    fields = data.get("fields", {})
    secrets_input = data.get("secrets", {})
    if not isinstance(fields, dict) or not isinstance(secrets_input, dict):
        raise HTTPException(422, "Invalid setup")
    if set(fields) - _SETUP_FIELDS[source] or set(secrets_input) - set(_SETUP_SECRETS[source]):
        raise HTTPException(422, "Unknown setup field")
    if any(not isinstance(v, str) or len(v) > 1000 or "\n" in v or "\r" in v for v in [*fields.values(), *secrets_input.values()]):
        raise HTTPException(422, "Invalid setup value")
    private.parent.mkdir(parents=True, exist_ok=True)
    private.touch(exist_ok=True)
    for key, value in secrets_input.items():
        if value:
            env = _SETUP_SECRETS[source][key]
            set_key(str(private), env, value)
            os.environ[env] = value
    if source == "instagram" and fields.get("app_id"):
        set_key(str(private), "META_APP_ID", fields["app_id"])
        os.environ["META_APP_ID"] = fields["app_id"]
    if source == "website" and fields.get("origins"):
        set_key(str(private), "WEBSITE_ALLOWED_ORIGINS", fields["origins"])
        os.environ["WEBSITE_ALLOWED_ORIGINS"] = fields["origins"]
    path = private.parent / "source-setup.json"
    saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    saved[source] = fields
    path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
    return {"status": "Awaiting verification", "detail": "Configuration saved on the server. Verify with a real signed or authenticated inbound event."}

@app.get("/api/v1/progress/{key}")
async def progress(key: str):
    from backend.progress import get_progress
    return get_progress(key)


@app.get("/health")
def health():
    if production():
        try:
            with Session() as s:
                s.execute(text("select 1"))
        except SQLAlchemyError:
            raise HTTPException(503, "Storage unavailable") from None
        return {"status": "ok", "database_status": "connected"}
    with Session() as s:
        s.execute(text("select id from leads limit 1"))
    host = engine.url.host or ""
    target = "Supabase PostgreSQL" if host.endswith(".supabase.com") else engine.dialect.name
    return {
        "database": engine.dialect.name,
        "database_target": target,
        "database_status": "connected",
        "mode": os.getenv("LLM_MODE", "live"),
        "status": "ok",
    }


@app.post("/api/v1/ingest/website")
def website(data: Website, x_website_token: str = Header(default="")):
    if os.getenv("LLM_MODE", "live") == "live":
        token = os.getenv("WEBSITE_INGEST_TOKEN", "")
        if not token:
            raise HTTPException(503, "Website intake is not configured")
        if not secrets.compare_digest(token.encode(), x_website_token.encode()):
            raise HTTPException(401, "Invalid website intake token")
        if data.consent is not True:
            raise HTTPException(422, "Website enquiries require contact consent")
    return ingest(data, version="v3_1")


@app.post("/api/v1/ingest/website-simulated")
def website_sample(data: SimulatedWebsite):
    return ingest(data, version="v3_1")


@app.post("/api/v1/ingest/crm")
def crm(data: dict, x_crm_token: str = Header(default="")):
    token = os.getenv("CRM_INGEST_TOKEN")
    if not token:
        raise HTTPException(503, "CRM intake disabled")
    if not secrets.compare_digest(token.encode(), x_crm_token.encode()):
        raise HTTPException(401, "Invalid CRM token")
    try:
        mapping = json.loads(os.getenv("CRM_FIELD_MAP") or "{}")
        if mapping:
            data = {k: data[v] for k, v in mapping.items() if v in data}
        parsed = CRM.model_validate(data)
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(422, "Invalid CRM payload or mapping")
    return ingest(parsed, version="v3_1")


@app.post("/api/v1/profile/{profile}")
def select_profile(profile: str):
    with lock:
        if profile not in [
            p["id"]
            for p in profiles()
            if p.get("eligible", p.get("configured", False))
        ]:
            raise HTTPException(409, "Profile is not currently eligible for live use")
        os.environ["GEMINI_ACTIVE_PROFILE"] = profile
        return {"profile": profile}


@app.post("/api/v1/ingest/crm-simulated")
def crm_sample(data: SimulatedCRM):
    return ingest(data, version="v3_1")


@app.post("/api/v1/ingest/instagram-simulated")
def instagram(data: SimulatedInstagram):
    return ingest(data, version="v3_1")


@app.get("/api/v1/integrations/instagram/webhook")
def instagram_webhook_verify(request: Request):
    verify_token = os.getenv("META_VERIFY_TOKEN", "")
    mode = request.query_params.get("hub.mode", "")
    supplied = request.query_params.get("hub.verify_token", "")
    challenge = request.query_params.get("hub.challenge", "")
    if not verify_token:
        raise HTTPException(503, "Instagram webhook verification is not configured")
    if mode != "subscribe" or not secrets.compare_digest(
        verify_token.encode(), supplied.encode()
    ):
        raise HTTPException(403, "Instagram webhook verification failed")
    return PlainTextResponse(challenge)


@app.post("/api/v1/integrations/instagram/webhook")
async def instagram_webhook(request: Request):
    secret = os.getenv("META_APP_SECRET", "")
    if not secret:
        raise HTTPException(503, "Instagram webhook signature validation is not configured")
    body = await request.body()
    signature = request.headers.get("x-hub-signature-256", "")
    expected_signature = "sha256=" + hmac.new(
        secret.encode(), body, hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected_signature, signature):
        raise HTTPException(401, "Invalid Instagram webhook signature")
    try:
        payload_data = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(422, "Invalid Instagram webhook payload")
    processed = 0
    for entry in payload_data.get("entry", []):
        for item in entry.get("messaging", []):
            message = item.get("message") or {}
            sender = (item.get("sender") or {}).get("id")
            text = message.get("text")
            message_id = message.get("mid")
            if message.get("is_echo") or not sender or not text or not message_id:
                continue
            ingest(
                Instagram(
                    event_id="meta:" + message_id,
                    sender=str(sender),
                    message={"text": text},
                ),
                version="v3_1",
            )
            processed += 1
    return {"status": "accepted", "processed_messages": processed}


hits = defaultdict(deque)
production_hits = defaultdict(deque)


@app.middleware("http")
async def guard(request, call_next):
    if production():
        path = request.url.path
        if request.method != "OPTIONS" and path != "/health":
            client = request.client.host if request.client else "unknown"
            if client not in production_hits and len(production_hits) >= 10000:
                cutoff = time.monotonic() - 60
                for key in list(production_hits):
                    if not production_hits[key] or production_hits[key][-1] < cutoff:
                        del production_hits[key]
                if len(production_hits) >= 10000:
                    return JSONResponse({"detail": "Rate limit unavailable"}, 503)
            queue = production_hits[client]
            now = time.monotonic()
            while queue and queue[0] < now - 60:
                queue.popleft()
            if len(queue) >= 60:
                return JSONResponse({"detail": "Try again in one minute"}, 429)
            queue.append(now)
        intake = path in {"/api/v1/ingest/website", "/api/v1/ingest/crm", "/api/v1/integrations/instagram/webhook"}
        public = path in {"/health", "/auth/login"} or path.startswith("/api/demo/") or intake or request.method == "OPTIONS"
        if not public:
            authorization = request.headers.get("authorization", "")
            token = authorization[7:] if authorization.startswith("Bearer ") else ""
            try:
                await run_in_threadpool(verify_operator, token)
            except HTTPException as exc:
                return JSONResponse({"detail": exc.detail}, exc.status_code)
        if path.startswith("/api/v1/source-setup/") and request.method != "GET":
            return JSONResponse({"detail": "Configure production credentials in the server environment"}, 403)
    if request.url.path.startswith("/api/demo/") and request.method == "POST":
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 2048:
                return JSONResponse({"detail": "Request too large"}, 413)
        request._body = bytes(body)
    if request.method == "POST":
        origin = request.headers.get("origin")
        if origin and origin not in (
            str(request.base_url).rstrip("/"),
            os.getenv("UI_ORIGIN", "http://localhost:5173"),
            "https://" + os.getenv("VERCEL_URL", ""),
        ) and origin not in website_allowed_origins():
            return JSONResponse({"detail": "Origin rejected"}, 403)
        key = request.headers.get("x-workflow", "")
        if len(key) == 36:
            request_id.set(key)
            stage("Capture")
        q = hits[request.client.host]
        now = time.monotonic()
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= 60:
            return JSONResponse({"detail": "Try again in one minute"}, 429)
        q.append(now)
        try:
            content_length = int(request.headers.get("content-length", "0"))
        except ValueError:
            return JSONResponse({"detail": "Invalid request size"}, 400)
        if content_length > 24000:
            return JSONResponse({"detail": "Payload too large"}, 413)
        size = 0
        chunks = []
        async for chunk in request.stream():
            size += len(chunk)
            if size > 24000:
                return JSONResponse({"detail": "Payload too large"}, 413)
            chunks.append(chunk)
        request._body = b"".join(chunks)
    response = await call_next(request)
    if production():
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.exception_handler(SQLAlchemyError)
async def unavailable(request, exc):
    return JSONResponse({"detail": "Storage unavailable"}, 503)


def cases():
    return json.loads(Path("cases.json").read_text(encoding="utf8"))


def payload(raw):
    if raw.get("simulation"):
        return SimulatedCRM(**raw)
    if "crm_id" in raw:
        return CRM(**raw)
    return Instagram(**raw) if "sender" in raw else Website(**raw)


@app.post("/api/v1/ingest/replay/{case_id}")
def replay(case_id: str):
    for case in cases():
        if case["id"] == case_id:
            return ingest(payload(case["raw"]))
    raise HTTPException(404, "Unknown case")


def fields(row, *names):
    return {k: getattr(row, k) for k in ("id", "created", *names)}


def recording_queue_status(events):
    queue = public_recording_queue()
    for case in queue:
        prefix = f"prewise-recording:{case['id']}:"
        event = next((e for e in events if (e.raw or {}).get("simulation") and (e.data or {}).get("event_id", "").startswith(prefix)), None)
        case["status"] = ("Pending" if not event else "Failed" if not event.result else
                          "In Review" if event.result.get("route") == "review" else "Processed")
        case["contact"] = ("•••@example.com" if case.get("email") else "••••")
    return queue


@app.get("/demo-readiness")
def demo_readiness():
    if production():
        raise HTTPException(404, "Not found")
    return {"status": "ready", "mode": os.getenv("LLM_MODE", "live"),
            "database": health()["database_target"], "queue_count": len(public_recording_queue()),
            "provider_order": ["groq", "gemini:1", "gemini:2", "gemini:3", "ollama"]}


@app.get("/api/v1/state")
def state():
    with Session() as s:

        def rows(t):
            return s.query(t).order_by(t.id.desc()).all()

        leads = [
            dict(
                **fields(l, "status", "route", "source", "score"),
                name=l.profile.get("name"),
                contact=(
                    "•••@" + l.email.split("@")[-1]
                    if l.email
                    else "••••" + l.phone[-3:]
                    if l.phone
                    else "Unknown"
                ),
            )
            for l in rows(Lead)
        ]
        events = rows(Receipt)
        integrations = []
        for name in sorted({(event.data or {}).get("source", "unknown") for event in events}):
            latest_event = next((event for event in events if (event.data or {}).get("source") == name and event.result), None)
            integrations.append(
                dict(
                    name=name,
                    type="Synthetic demonstration" if latest_event and latest_event.raw.get("simulation") else "Inbound event",
                    configured=None,
                    state="Simulated event received" if latest_event and latest_event.raw.get("simulation") else "Event received" if latest_event else "No completed event",
                    last=latest_event.created if latest_event else None,
                    setup="See Source connections for configuration status",
                )
            )
        website_parts = [bool(os.getenv("WEBSITE_INGEST_TOKEN")), bool(website_allowed_origins())]
        instagram_parts = [bool(os.getenv("META_VERIFY_TOKEN")), bool(os.getenv("META_APP_SECRET")), bool(os.getenv("META_ACCESS_TOKEN")), bool(os.getenv("META_APP_ID"))]
        website_verified = any((event.data or {}).get("source") == "website" and event.result and not event.raw.get("simulation") for event in events)
        instagram_verified = any((event.data or {}).get("source") == "instagram" and event.result and not event.raw.get("simulation") for event in events)
        crm_verified = any((event.data or {}).get("source") == "crm" and event.result and not event.raw.get("simulation") for event in events)
        website_status = "Connected" if all(website_parts) and website_verified else "Configured" if all(website_parts) else "Configuration incomplete" if any(website_parts) else "Not configured"
        instagram_status = "Connected" if all(instagram_parts) and instagram_verified else "Configured" if all(instagram_parts) else "Configuration incomplete" if any(instagram_parts) else "Not configured"
        source_connections = [
            {
                "source": "Website",
                "status": website_status,
                "detail": "Server-side token and allowed origins are present; end-to-end website handshake not verified" if website_status == "Configured" else "Requires server-side WEBSITE_INGEST_TOKEN and WEBSITE_ALLOWED_ORIGINS",
                "endpoint": "POST /api/v1/ingest/website",
            },
            {
                "source": "Instagram",
                "status": instagram_status,
                "detail": "Required server-side values are present; Meta webhook subscription still needs independent verification" if instagram_status == "Configured" else "Requires META_APP_ID, META_VERIFY_TOKEN, META_APP_SECRET and META_ACCESS_TOKEN",
                "endpoint": "GET/POST /api/v1/integrations/instagram/webhook",
            },
            {
                "source": "CRM",
                "status": "Connected" if os.getenv("CRM_INGEST_TOKEN") and crm_verified else "Configured" if os.getenv("CRM_INGEST_TOKEN") else "Not configured",
                "detail": "Inbound CRM authentication is configured; outbound CRM upsert adapter is not implemented" if os.getenv("CRM_INGEST_TOKEN") else "Requires server-side CRM_INGEST_TOKEN; inbound endpoint only",
                "endpoint": "POST /api/v1/ingest/crm",
            },
        ]
        evaluation_rows = [
            {**item.report, "timestamp": item.created}
            for item in rows(Evaluation)
            if isinstance(item.report, dict)
            and item.report.get("record_type") == "workflow_execution"
        ]
        # Preserve visibility of the historic live executions whose original
        # evaluation rows predate per-execution records.
        recorded_events = {item.get("event_id") for item in evaluation_rows}
        for event in events:
            event_id = (event.raw or {}).get("event_id")
            if not event.result or event_id in recorded_events:
                continue
            if event_id not in {"C01", "C07", "C13", "C24"}:
                continue
            model = event.result.get("model") or {}
            evaluation_rows.append(
                {
                    "record_type": "workflow_execution",
                    "execution_id": model.get("execution_id") or f"historical-{event_id}",
                    "event_id": event_id,
                    "timestamp": event.created,
                    "source": event.data.get("source"),
                    "provider": model.get("provider", "unknown"),
                    "model": model.get("model"),
                    "prompt": model.get("prompt"),
                    "extraction": event.result.get("extraction"),
                    "schema_valid": True,
                    "score": event.result.get("score"),
                    "confidence": (event.result.get("score") or {}).get("confidence"),
                    "route": event.result.get("route"),
                    "status": event.result.get("status"),
                    "latency_ms": model.get("latency_ms"),
                    "tokens": model.get("tokens"),
                    "fallbacks": model.get("attempts", []),
                    "persistence": "historical receipt",
                    "review_state": "review" if event.result.get("route") == "review" else "not required",
                }
            )
        review_rows = rows(Review)
        review_by_lead = {}
        for review in review_rows:
            prior = review_by_lead.get(review.lead_id)
            if prior is None or (prior.get("resolution") and not review.resolution):
                review_by_lead[review.lead_id] = {"reason": review.reason, "resolution": review.resolution}
        for lead in leads:
            lead["review"] = review_by_lead.get(lead["id"], {"reason": None, "resolution": "Not required"})
        benchmark_rows = [
            item for item in rows(Evaluation)
            if not isinstance(item.report, dict) or item.report.get("record_type") != "workflow_execution"
        ]
        report = benchmark_rows[0].report if benchmark_rows else None
        return dict(
            leads=leads,
            mode=os.getenv("LLM_MODE", "live"),
            database="Supabase PostgreSQL" if production() else health()["database_target"],
            database_status="connected",
            providers=provider_health(),
            profiles=profiles(),
            activity=[fields(a, "lead_id", "detail") for a in rows(Activity)[:50]],
            audit=[
                dict(
                    **fields(a, "event_id"),
                    model=a.detail["model"],
                    route=a.detail["route"],
                    lead_id=a.detail["id"],
                )
                for a in rows(Audit)[:100]
            ],
            errors=[fields(a, "event_id", "kind", "state") for a in rows(Error)],
            pending=[e.id for e in events if not e.result],
            messages=s.query(Outbox).filter_by(state="simulated").count(),
            incoming_queue=recording_queue_status(events),
            review_counts={
                "open": sum(1 for item in review_by_lead.values() if not item.get("resolution")),
                "resolved": sum(1 for item in review_by_lead.values() if item.get("resolution")),
            },
            evaluation_records=evaluation_rows,
            integrations=integrations,
            source_connections=source_connections,
            report=report,
        )


@app.get("/api/v1/evaluation/benchmark")
def benchmark_metadata():
    # The labelled fixtures are only exposed by this explicit benchmark route,
    # never as part of the operational incoming-enquiry state.
    data = cases()
    with Session() as s:
        completed = s.query(Evaluation).all()
    return {
        "case_count": len(data),
        "groups": dict(Counter(item.get("group", "Unlabelled") for item in data)),
        "prompts": ["v1", "v2", "v3"],
        "mode": os.getenv("LLM_MODE", "live"),
        "last_report_available": any(
            bool(row.report) and row.report.get("record_type") != "workflow_execution"
            for row in completed
        ),
    }


@app.get("/api/v1/leads/{lid}")
def detail(lid: int):
    with Session() as s:
        l = s.get(Lead, lid)
        if not l:
            raise HTTPException(404, "Unknown lead")

        def history(t, *names):
            return [
                fields(a, *names)
                for a in s.query(t).filter_by(lead_id=lid).order_by(t.id.desc())
            ]

        return dict(
            **fields(l, "profile", "score", "status", "route", "source"),
            actions=[
                a
                for a in edges[l.status]
                if a in ("CLOSED", "HANDED_OVER", "OPTED_OUT")
            ],
            events=history(Receipt, "raw", "result"),
            activity=history(Activity, "detail"),
            messages=history(Outbox, "message", "booking", "state"),
            reviews=history(Review, "reason", "resolution"),
        )


@app.post("/api/v1/leads/{lid}/{action}")
def update(lid: int, action: str):
    with (
        register_stop([lid] if action in ("OPTED_OUT", "HANDED_OVER") else [], operation=f"operator:{lid}:{action}"),
        lock,
        Session.begin() as s,
        lease(s),
    ):
        l = s.get(Lead, lid)
        if (
            not l
            or action not in ["CLOSED", "OPTED_OUT", "HANDED_OVER"]
            or action not in edges[l.status]
        ):
            target = action if action in edges else "unsupported"
            source = l.status if l else "missing"
            s.add(
                Audit(
                    detail=dict(
                        id=lid,
                        model={"provider": "rules"},
                        route="transition rejected",
                        source_status=source,
                        target_status=target,
                    )
                )
            )
            if l:
                s.add(
                    Activity(
                        lead_id=lid, detail=f"Rejected transition {source} → {target}"
                    )
                )
        else:
            move(s, l, action)
            l.route = {
                "CLOSED": "closed",
                "OPTED_OUT": "suppress",
                "HANDED_OVER": "review",
            }[action]
            if action == "HANDED_OVER":
                ensure_review(s, lid, "Operator requested")
            elif action == "CLOSED":
                open_reviews = s.query(Review).filter_by(lead_id=lid, resolution=None).all()
                for a in open_reviews:
                    a.resolution = action
                if open_reviews:
                    s.add(Activity(lead_id=lid, detail="Human review resolved by operator · lead closed"))
            return {"status": l.status}
    # Commit the rejection evidence before returning the conflict.
    raise HTTPException(409, "Illegal action")


@app.post("/api/v1/recover/{eid}")
def recover(eid: int):
    with Session() as s:
        r = s.get(Receipt, eid)
        if not r or r.result:
            raise HTTPException(409, "No pending receipt")
        return ingest(payload(r.raw))


@app.post("/api/v1/retry/{eid}")
def retry(eid: int):
    with lock, Session.begin() as s, lease(s):
        error = s.get(Error, eid)
        if not error or error.state != "open":
            raise HTTPException(409, "No open error")
        r = s.get(Receipt, error.event_id)
        l = s.get(Lead, r.lead_id)
        if (
            l.status in ("CLOSED", "OPTED_OUT")
            or s.query(Receipt)
            .filter(Receipt.lead_id == l.id, Receipt.id > r.id)
            .first()
        ):
            error.state = "suppressed"
        elif error.kind == "delivery":
            row = s.query(Outbox).filter_by(event_id=r.id).one()
            if l.status != "SCORED":
                error.state = "suppressed"
            else:
                try:
                    if not dispatch(s, row.id):
                        error.state = "suppressed"
                        return {"status": error.state}
                except Exception:
                    raise HTTPException(503, "Simulation failed")
                move(s, l, "FOLLOW_UP_SENT")
                l.route = "consult" if row.booking else "follow-up"
                error.state = "resolved"
        else:
            error.state = "retried"
            from backend.providers import ProviderManager
            from backend.workflow import process

            return process(s, r, ProviderManager(), "v3", True)
        return {"status": error.state}


@app.post("/api/v1/evaluate")
def evaluate_mock():
    from scripts.evaluate import run

    if os.getenv("LLM_MODE", "live") != "mock":
        raise HTTPException(403, "Live evaluations require CLI approval")
    return run()


app.add_middleware(
    CORSMiddleware,
    allow_origins=list(
        dict.fromkeys(
            ([os.environ["UI_ORIGIN"]] if production() else
             [os.getenv("UI_ORIGIN", "http://localhost:5173"), *website_allowed_origins()])
        )
    ),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization", "X-Workflow", "X-Website-Token", "X-CRM-Token", "X-Hub-Signature-256"],
)
from backend.reviewer import router as reviewer_router
app.include_router(reviewer_router)
