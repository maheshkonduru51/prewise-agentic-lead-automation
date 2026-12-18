import hashlib
import json
import logging
import os
import time
from uuid import uuid4
from collections import Counter
from contextlib import contextmanager
from threading import RLock

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError

from backend.db import Activity, Audit, Error, Evaluation, Lead, Outbox, Receipt, Review, Session
from backend.domain import LeadInput, Qualification, contacts, normalize, transition
from backend.progress import stage
from backend.progress import request_id
from backend.intent import assess
from backend.db import QualificationRecord, FollowUp, Integration
from backend.rules import R, enrich, evidence, safety, score, needs_review
from backend.coordination import has_stop, lease, stop_signal

lock = RLock()
consent_lock = RLock()
pending_stops = Counter()


@contextmanager
def register_stop(keys, operation=None):
    """Make an incoming stop visible even while qualification holds the worker lock."""
    with stop_signal(keys, operation if operation is not None else str(uuid4())):
        with consent_lock:
            pending_stops.update(keys)
        try:
            yield
        finally:
            with consent_lock:
                pending_stops.subtract(keys)
                for key in keys:
                    if not pending_stops[key]:
                        del pending_stops[key]


def stop_waiting(s, lead):
    keys = [lead.id, lead.email, lead.phone]
    if has_stop(s, keys):
        return True
    if not pending_stops:
        from backend.coordination import enabled
        if not enabled():
            return False
    senders = [("sender", r.raw["sender"]) for r in s.query(Receipt).filter_by(lead_id=lead.id) if "sender" in r.raw]
    if has_stop(s, senders):
        return True
    with consent_lock:
        if not pending_stops:
            return False
        if any(pending_stops[k] for k in (lead.id, lead.email, lead.phone)):
            return True
        return any(
            pending_stops[("sender", r.raw["sender"])]
            for r in s.query(Receipt).filter_by(lead_id=lead.id)
            if "sender" in r.raw
        )


def suppress_row(s, row):
    if row.state != "simulated":
        row.state = "suppressed"
    if row.booking in ("scheduled", "queued", "pending", "awaiting preference"):
        row.booking = "suppressed"
    s.add(
        Activity(
            lead_id=row.lead_id, detail=f"Outbox #{row.id} suppressed by consent policy"
        )
    )


def dispatch(s, row_id):
    """Reload both records. A stale worker snapshot never authorizes delivery."""
    with lock:
        s.flush()
        row = s.get(Outbox, row_id, populate_existing=True)
        if not row or row.state not in (
            "pending",
            "queued",
            "failed",
            "processing",
            "scheduled",
        ):
            return False
        lead = s.get(Lead, row.lead_id, populate_existing=True, with_for_update=True)
        with consent_lock:
            if lead.status in ("OPTED_OUT", "HANDED_OVER", "CLOSED") or stop_waiting(
                s, lead
            ):
                suppress_row(s, row)
                return False
            simulate(row)
            return True


def move(s, l, state):
    old = l.status
    l.status = transition(old, state)
    s.add(Activity(lead_id=l.id, detail=f"{old} → {state}"))
    if state in ("OPTED_OUT", "HANDED_OVER"):
        for row in s.query(Outbox).filter_by(lead_id=l.id):
            if row.state not in ("simulated", "suppressed") or row.booking in (
                "scheduled",
                "queued",
                "pending",
                "awaiting preference",
            ):
                suppress_row(s, row)
        for err in (
            s.query(Error)
            .join(Receipt)
            .filter(
                Receipt.lead_id == l.id,
                Error.state == "open",
                or_(state == "OPTED_OUT", Error.kind == "delivery"),
            )
        ):
            err.state = "suppressed"


class SupabaseCRM:
    def __init__(self, s):
        self.s = s

    def identify(self, x):
        email, phone = contacts(x)
        filters = []
        if email:
            filters.append(Lead.email == email)
        if phone:
            filters.append(Lead.phone == phone)
        matches = self.s.query(Lead).filter(or_(*filters)).all() if filters else []
        conflict = len(matches) > 1 or any(
            (email and l.email and l.email != email)
            or (phone and l.phone and l.phone != phone)
            for l in matches
        )
        if conflict:
            for l in matches:
                if safety(x) == "opt-out" and l.status != "OPTED_OUT":
                    move(self.s, l, "OPTED_OUT")
                    l.route = "suppress"
            email = phone = None
        duplicate = bool(matches and not conflict)
        l = matches[0] if duplicate else Lead(source=x.source)
        l.email = l.email or email
        l.phone = l.phone or phone
        self.s.add(l)
        self.s.flush()
        return (
            l,
            duplicate,
            "identity conflict"
            if conflict
            else None
            if filters
            else "identity unknown",
        )


def simulate(row):
    row.state = "simulated"


PROFILE_FACTS = (
    "name",
    "email",
    "phone",
    "company",
    "industry",
    "location",
    "need",
    "budget",
    "currency",
    "timeline",
    "authority",
    "decision_maker",
    "decision_maker_role",
)


def name_key(value):
    """Compare names conservatively without changing their stored spelling."""
    key = " ".join((value or "").split()).casefold()
    return "" if key in {"unknown", "null", "none", "n/a"} else key


def merge_profile(previous, current):
    """Carry facts forward, never evidence, questions or confidence from an old event."""
    merged = {**(previous or {}), **current}
    for key in PROFILE_FACTS:
        if key not in current:
            continue
        value = current.get(key)
        if value is None or (
            isinstance(value, str)
            and value.strip().casefold() in {"", "unknown", "null", "none", "n/a"}
        ):
            merged[key] = (previous or {}).get(key)
    # There is no verification flag. Protect every established name on intake.
    if previous and name_key(previous.get("name")):
        merged["name"] = previous["name"]
    # An explicit denial supersedes the previous role, unlike a missing answer.
    if current.get("decision_maker") is False:
        merged["authority"] = merged["decision_maker_role"] = None
    return merged


def ensure_review(s, lid, reason):
    if not s.query(Review).filter_by(lead_id=lid, resolution=None).first():
        s.add(Review(lead_id=lid, reason=reason))


def process(s, r, manager, version, retry):
    x = LeadInput(**r.data)
    flag = safety(x)
    stage("Deduplicate")
    if retry:
        l, dup, reason = s.get(Lead, r.lead_id), r.result["duplicate"], None
    else:
        l, dup, reason = SupabaseCRM(s).identify(x)
    if x.source == "instagram":
        # A sender handle may suppress delivery but cannot authorize a merge.
        prior = (
            s.query(Lead)
            .join(Receipt)
            .filter(Receipt.raw["sender"].as_string() == r.raw["sender"])
            .all()
        )
        if flag == "opt-out" or any(a.status == "OPTED_OUT" for a in prior):
            flag = "opt-out"
            for a in prior:
                if a.status != "OPTED_OUT":
                    move(s, a, "OPTED_OUT")
                    a.route = "suppress"
    r.lead_id = l.id
    s.add(Activity(lead_id=l.id, detail=f"{x.source} event #{r.id}"))
    meta = {"provider": "rules", "prompt": version}
    stage("Qualify")
    if flag or l.status == "OPTED_OUT":
        q = evidence(x)
        if version in ("v3", "v3_1"):
            from backend.qualification_v3 import ground

            q = ground(q, x, simulated=True)
    else:
        try:
            q, meta = manager.qualify(x, version)
        except Exception as exc:
            q = None
            meta = getattr(
                exc,
                "metadata",
                dict(provider="unavailable", prompt=version, attempts=[]),
            )
    failed = q is None
    q = enrich(q or Qualification(confidence=0), x)
    stage("Store")
    event_profile = q.model_dump()
    if x.name:
        event_profile["name"] = x.name
    if x.company:
        event_profile["company"] = x.company
    l.profile = merge_profile(l.profile, event_profile)
    submitted_name = name_key(event_profile.get("name"))
    name_conflict = bool(
        submitted_name and submitted_name != name_key(l.profile.get("name"))
    )
    s.flush()
    stage("Score")
    sc = score(q, x)
    stage("Route")
    decision = assess(x, q, sc.category)
    if (
        decision["intent"] == "explicit low commercial intent"
        and reason == "identity unknown"
    ):
        # A contact is unnecessary for a silent park. Never bypass identity conflicts.
        reason = None
    reason = flag or reason or ("qualification failed" if failed else None)
    if not reason and decision["decision_confidence"] < R["min_confidence"]:
        reason = "low confidence"
    if l.status == "OPTED_OUT":
        reason = "opt-out"
    if reason and reason != "low confidence":
        decision["explanation"] = "Automatic action blocked by " + reason + "."
    if failed:
        s.add(Error(event_id=r.id, kind="qualification"))
    if retry:
        # Successful retry refreshes evidence but leaves release to an operator.
        for review in s.query(Review).filter_by(
            lead_id=l.id, resolution=None, reason="qualification failed"
        ):
            review.resolution = "reprocessed"
        reason = reason or "recovered qualification awaiting human decision"
    if l.status not in ["OPTED_OUT", "CLOSED", "HANDED_OVER"]:
        move(s, l, "QUALIFYING")
        move(s, l, "SCORED")
    route = "park"
    stage("Act")
    if flag == "opt-out" or l.status == "OPTED_OUT":
        if l.status != "OPTED_OUT":
            move(s, l, "OPTED_OUT")
        if needs_review(x):
            ensure_review(
                s, l.id, "Manual assistance only — marketing opt-out remains active"
            )
            decision["explanation"] = (
                "Human review requested. Automated outreach remains suppressed."
            )
        route = "suppress"
    elif not reason and l.status == "SCORED" and stop_waiting(s, l):
        route = "suppress"
        reason = "outreach hold pending"
        decision["explanation"] = (
            "An incoming outreach hold blocked automated outreach."
        )
    elif reason or l.status == "HANDED_OVER":
        if l.status != "HANDED_OVER" and l.status != "CLOSED":
            move(s, l, "HANDED_OVER")
        ensure_review(s, l.id, reason or "existing handover")
        route = "review"
    elif l.status == "CLOSED":
        route = "closed"
    elif sc.category != "COLD":
        count = s.query(Outbox).filter_by(lead_id=l.id).count()
        if count >= int(os.getenv("MAX_FOLLOWUPS", "2")):
            route = "cap"
        else:
            hot = sc.category == "HOT"
            route = "consult" if hot else "follow-up"
            slots = os.getenv("DEMO_SLOTS")
            message = "Thanks for asking about " + evidence(x).need + ". "
            if hot:
                message += (
                    (
                        "Which demo slot suits you? " + slots
                        if slots
                        else "What time would suit you for a consultation?"
                    )
                    + " "
                    + " ".join(q.questions[:1])
                )
            else:
                message += (
                    " ".join(q.questions) or "Would you like to discuss next steps?"
                )
            row = Outbox(
                state="queued",
                lead_id=l.id,
                event_id=r.id,
                message=message,
                booking="awaiting preference" if hot else None,
            )
            s.add(row)
            s.flush()
            s.add(FollowUp(outbox_id=row.id, purpose=route))
            try:
                sent = dispatch(s, row.id)
            except Exception:
                row.state = "failed"
                s.add(Error(event_id=r.id, kind="delivery"))
                route = "delivery failed"
            else:
                if sent:
                    move(s, l, "FOLLOW_UP_SENT")
                else:
                    route = "suppress"
                    reason = "dispatch blocked"
                    decision["explanation"] = "Consent check blocked dispatch."
    l.score = sc.model_dump()
    l.route = route
    if route == "review" and not reason:
        reason = "existing handover"
    if route == "review" and reason != "low confidence":
        decision["explanation"] = "Human review required: " + reason + "."
    if name_conflict:
        warning = (
            "Submitted name differs from the saved name. The saved name was retained."
        )
        decision["name_conflict"] = True
        decision["explanation"] += " " + warning
        s.add(Activity(lead_id=l.id, detail=f"Event #{r.id}: {warning}"))
    result = dict(
        execution_id=request_id.get() or str(uuid4()),
        decision=decision,
        id=l.id,
        source=x.source,
        event=r.id,
        profile=l.profile,
        event_profile=event_profile,
        score=l.score,
        route=route,
        status=l.status,
        duplicate=dup,
        replay=False,
        model=meta,
        reason=reason,
    )
    from backend.recording_cases import assess_recording_case, expected_for_event

    recording_case = expected_for_event(x.event_id)
    recording_assessment = assess_recording_case(recording_case, result)
    if recording_assessment:
        result["recording_assessment"] = recording_assessment
    if meta.get("mode") == "live":
        meta.setdefault("execution_id", result["execution_id"])
    if version in ("v3", "v3_1"):
        from backend.qualification_v3 import extraction

        result["extraction"] = extraction(q)
    r.result = result
    s.add(QualificationRecord(event_id=r.id, profile=event_profile, model=meta))
    channel = x.source + "-simulated" if r.raw.get("simulation") else x.source
    connection = s.query(Integration).filter_by(source=channel).first()
    if not connection:
        connection = Integration(source=channel)
        s.add(connection)
    connection.last_event_id = r.id
    s.add(Audit(event_id=r.id, detail=result))
    s.add(
        Evaluation(
            report={
                "record_type": "workflow_execution",
                "event_record_id": r.id,
                "execution_id": result["execution_id"],
                "source_event_id": x.event_id,
                "event_id": x.event_id,
                "source": x.source,
                "mode": os.getenv("LLM_MODE", "live"),
                "provider": meta.get("provider"),
                "model": meta.get("model"),
                "profile": meta.get("profile"),
                "prompt": meta.get("prompt"),
                "extraction": result.get("extraction", event_profile),
                "schema_valid": not failed,
                "score": result["score"],
                "confidence": decision.get("decision_confidence", q.confidence),
                "reason": decision.get("explanation"),
                "route": route,
                "status": l.status,
                "outcome": (
                    "Human review"
                    if route == "review"
                    else "Simulated consultation"
                    if route == "consult"
                    else "Simulated follow-up"
                    if route == "follow-up"
                    else "Parked"
                    if route == "park"
                    else "Suppressed"
                    if route == "suppress"
                    else route
                ),
                "latency_ms": meta.get("latency_ms"),
                "input_tokens": meta.get("input_tokens"),
                "output_tokens": meta.get("output_tokens"),
                "total_tokens": meta.get("total_tokens", meta.get("tokens")),
                "fallbacks": meta.get("attempts", []),
                "review_state": "In review" if route == "review" else "Not required",
                "recording_assessment": recording_assessment,
                "persistence": "Stored with lead event transaction",
            }
        )
    )
    return result


def ingest(data, factory=Session, manager=None, version="v3", retry=False):
    stage("Normalize")
    x = normalize(data)
    channel = x.source + "-simulated" if getattr(data, "simulation", False) else x.source
    key = channel + ":" + x.event_id
    if manager is None:
        from backend.providers import ProviderManager

        manager = ProviderManager()
    keys = [v for v in contacts(x) if v]
    if x.source == "instagram":
        keys.append(("sender", data.sender))
    with (
        register_stop(
            keys if safety(x) in ("opt-out", "sensitive or human request") else []
        ),
        lock,
    ):
        for i in range(3):
            try:
                conflict = False
                with factory.begin() as s:
                    r = s.query(Receipt).filter_by(key=key).first()
                    if not r:
                        r = Receipt(key=key, raw=data.model_dump(), data=x.model_dump())
                        s.add(r)
                    elif r.raw != data.model_dump():
                        conflict = True
                        # Commit the rejection before returning 409. Never store the
                        # conflicting contact details or message in the audit.
                        fingerprint = hashlib.sha256(
                            json.dumps(data.model_dump(), sort_keys=True).encode()
                        ).hexdigest()
                        if (
                            not s.query(Audit.id)
                            .filter(
                                Audit.event_id == r.id,
                                Audit.detail["rejected_digest"].as_string()
                                == fingerprint,
                            )
                            .first()
                        ):
                            s.add(
                                Audit(
                                    event_id=r.id,
                                    detail=dict(
                                        id=r.lead_id,
                                        route="event conflict",
                                        model={"provider": "none"},
                                        rejected_digest=fingerprint,
                                    ),
                                )
                            )
                    elif r.result:
                        return dict(r.result, replay=True)
                if conflict:
                    raise HTTPException(409, "Event key reused with different payload")
                with factory.begin() as s:
                    with lease(s):
                        r = s.query(Receipt).filter_by(key=key).with_for_update().one()
                        if r.result:
                            return dict(r.result, replay=True)
                        return process(s, r, manager, version, False)
            except SQLAlchemyError:
                stage("Store", True)
                logging.error(json.dumps(dict(error="storage", attempt=i + 1)))
                if i < 2:
                    time.sleep(0.05 * 2**i)
        raise HTTPException(503, "Storage unavailable. Replay the same event key.")
