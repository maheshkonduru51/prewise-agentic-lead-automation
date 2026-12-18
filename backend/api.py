import json
import os
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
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
from backend.domain import CRM, SimulatedCRM, Instagram, Website, edges
import secrets
from fastapi import Header
from backend.progress import request_id, stage, states
from backend.providers import health as provider_health
from backend.providers import profiles
from backend.workflow import dispatch, ingest, lock, move, register_stop, ensure_review

app = FastAPI(title="Prewise Digital")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("UI_ORIGIN", "http://localhost:5173")],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Workflow"],
)


@app.get("/api/v1/progress/{key}")
async def progress(key: str):
    return states.get(key, {})


@app.get("/health")
def health():
    with Session() as s:
        s.execute(text("select id from leads limit 1"))
    return {"database": engine.dialect.name, "status": "ok"}


@app.post("/api/v1/ingest/website")
def website(data: Website):
    return ingest(data)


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
    return ingest(parsed)


@app.post("/api/v1/profile/{profile}")
def select_profile(profile: str):
    with lock:
        if profile not in [p["id"] for p in profiles() if p["configured"]]:
            raise HTTPException(409, "Profile has no configured credential")
        os.environ["GEMINI_ACTIVE_PROFILE"] = profile
        return {"profile": profile}


@app.post("/api/v1/ingest/crm-simulated")
def crm_sample(data: SimulatedCRM):
    return ingest(data)


@app.post("/api/v1/ingest/instagram-simulated")
def instagram(data: Instagram):
    return ingest(data)


hits = defaultdict(deque)


@app.middleware("http")
async def guard(request, call_next):
    if request.method == "POST":
        origin = request.headers.get("origin")
        if origin and origin not in (
            str(request.base_url).rstrip("/"),
            os.getenv("UI_ORIGIN", "http://localhost:5173"),
        ):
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
        if int(request.headers.get("content-length", "0")) > 24000:
            return JSONResponse({"detail": "Payload too large"}, 413)
        size = 0
        chunks = []
        async for chunk in request.stream():
            size += len(chunk)
            if size > 24000:
                return JSONResponse({"detail": "Payload too large"}, 413)
            chunks.append(chunk)
        request._body = b"".join(chunks)
    return await call_next(request)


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
        for name, kind, secret, setup in [
            ("website", "Simulator", "", "Use the enquiry form"),
            (
                "crm",
                "Inbound API",
                "CRM_INGEST_TOKEN",
                "POST /api/v1/ingest/crm with X-CRM-Token",
            ),
            ("instagram", "Simulator", "", "Use the DM playground"),
            (
                "Meta",
                "Webhook",
                "META_APP_SECRET",
                "Configure token, signature and app permissions",
            ),
            (
                "Google Forms",
                "Apps Script",
                "FORMS_SECRET",
                "Sign a submission via Apps Script",
            ),
            (
                "Telegram",
                "Bot",
                "TELEGRAM_TOKEN",
                "Register a bot and verify webhook secret",
            ),
            (
                "Website webhook",
                "Webhook",
                "WEBSITE_SECRET",
                "Verify signed requests before normalizing",
            ),
            (
                "External CRM",
                "Destination",
                "-",
                "Select an approved CRM and implement upsert",
            ),
        ]:
            latest = next(
                (
                    e.created
                    for e in events
                    if e.data["source"] == name
                    and e.result
                    and not e.raw.get("simulation")
                ),
                None,
            )
            integrations.append(
                dict(
                    name=name,
                    type=kind,
                    configured=not secret or bool(os.getenv(secret)),
                    state=("enabled" if os.getenv(secret) else "disabled")
                    if name == "crm"
                    else "interface only"
                    if secret
                    else "available",
                    last=latest,
                    setup=setup,
                )
            )
        report = s.query(Evaluation).order_by(Evaluation.id.desc()).first()
        return dict(
            leads=leads,
            mode=os.getenv("LLM_MODE", "mock"),
            database=health()["database"],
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
            cases=cases(),
            integrations=integrations,
            report=report.report if report else None,
        )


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
        register_stop([lid] if action in ("OPTED_OUT", "HANDED_OVER") else []),
        lock,
        Session.begin() as s,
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
                for a in s.query(Review).filter_by(lead_id=lid, resolution=None):
                    a.resolution = action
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
    with lock, Session.begin() as s:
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

    if os.getenv("LLM_MODE", "mock") != "mock":
        raise HTTPException(403, "Live evaluations require CLI approval")
    return run()
