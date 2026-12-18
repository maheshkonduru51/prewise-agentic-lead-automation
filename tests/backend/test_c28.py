"""C28 uses the original Instagram payload and isolated local sessions."""

import json
from pathlib import Path
from unittest.mock import patch
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend import api
from backend import workflow
from backend.db import Base, Lead, Activity, Review, Outbox, FollowUp, Audit, Receipt
from backend.domain import Instagram, Website, transition

original = Instagram(
    **next(
        c["raw"]
        for c in json.loads(Path("cases.json").read_text(encoding="utf8"))
        if c["id"] == "C28"
    )
)


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    engine = create_engine("sqlite:///" + (tmp_path / "c28.db").as_posix())
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(api, "Session", factory)
    with patch("socket.socket.connect", side_effect=AssertionError("offline")):
        yield factory
    engine.dispose()


def web(key, text="Need SEO"):
    return Website(event_id=key, email="demo28@example.com", enquiry=text)


def send(store, data):
    return workflow.ingest(data, store, version="v3_1")


@pytest.mark.parametrize(
    "data",
    [
        original,
        web("rep", "I want a human representative"),
        web("call", "Please have a human call me by phone"),
    ],
)
def test_explicit(store, data):
    result = send(store, data)
    assert result["status"] == "HANDED_OVER" and result["route"] == "review"
    assert send(store, data) == dict(result, replay=True)
    with store() as s:
        assert s.query(Review).one().resolution is None
        assert s.query(Audit).one().detail["reason"] == "sensitive or human request"
        assert s.query(Receipt).count() == 1
        assert (
            s.query(Activity).filter(Activity.detail.contains("HANDED_OVER")).count()
            == 1
        )
        assert s.query(Outbox).count() == s.query(FollowUp).count() == 0


@pytest.mark.parametrize("state", ["pending", "queued", "processing"])
def test_queue(store, state):
    with patch.object(workflow, "dispatch", return_value=False):
        assert send(store, web("first"))["status"] == "SCORED"
    with store.begin() as s:
        assert s.query(FollowUp).count() == 1
        s.query(Outbox).one().state = state
    with store() as worker, patch.object(workflow, "simulate") as transport:
        stale = worker.query(Outbox).one()
        assert stale.state == state
        assert send(store, original)["status"] == "HANDED_OVER"
        assert not workflow.dispatch(worker, stale.id)
        with store.begin() as s:
            row = s.query(Outbox).one()
            assert row.state == "suppressed"
            row.state = (
                "queued"  # emulate stale queue restoration to exercise final guard
            )
        with store.begin() as s:
            assert not workflow.dispatch(s, stale.id)
        assert (
            send(store, web("buy", "I am founder, need SEO today budget USD 2500"))[
                "route"
            ]
            == "review"
        )
        transport.assert_not_called()
    with store() as s:
        assert s.query(Lead).one().status == "HANDED_OVER"
        assert s.query(Review).count() == s.query(FollowUp).count() == 1
        assert s.query(Outbox).one().state == "suppressed"


def reject(store, target):
    def snapshot():
        with store() as s:
            lead = s.query(Lead).one()
            return {c.name: getattr(lead, c.name) for c in Lead.__table__.columns}

    before = snapshot()
    with pytest.raises(HTTPException) as error:
        api.update(1, target)
    assert error.value.status_code == 409 and before == snapshot()
    with store() as s:
        record = s.query(Audit).order_by(Audit.id.desc()).first().detail
        assert (
            record["route"] == "transition rejected"
            and record["target_status"] == target
        )
        assert record["source_status"] == before["status"]


def test_operator(store):
    assert send(store, web("initial"))["status"] == "FOLLOW_UP_SENT"
    reject(store, "SCORED")
    assert api.update(1, "HANDED_OVER") == {"status": "HANDED_OVER"}
    with store() as s:
        initial = s.query(Review).one()
    reject(store, "HANDED_OVER")
    assert send(store, original)["id"] == 1
    with store() as s:
        review = s.query(Review).one()
        assert (
            review.id == initial.id
            and review.reason == "Operator requested"
            and review.resolution is None
        )
    assert api.update(1, "CLOSED") == {"status": "CLOSED"}
    reject(store, "HANDED_OVER")
    with pytest.raises(ValueError):
        transition("CLOSED", "HANDED_OVER")
    with store() as s:
        assert s.query(Review).one().resolution == "CLOSED"
        assert (
            s.query(Activity)
            .filter(Activity.detail.startswith("Rejected transition"))
            .count()
            == 3
        )
        assert s.query(Audit).filter_by(event_id=None).count() == 3


@pytest.mark.parametrize(
    "text",
    [
        "Stop automated responses and speak to an employee",
        "Unsubscribe and let me talk to a human",
    ],
)
def test_joint(store, text):
    result = send(store, web("joint", text))
    assert result["status"] == "OPTED_OUT" and result["route"] == "suppress"
    with store() as s:
        review = s.query(Review).one()
        assert "Manual assistance" in review.reason
        assert (
            "Human review requested"
            in s.query(Audit).one().detail["decision"]["explanation"]
        )
    send(store, original)
    assert (
        send(store, web("again", "Resume marketing. Need SEO"))["route"] == "suppress"
    )
    reject(store, "HANDED_OVER")
    with store() as s:
        assert (
            s.query(Review).one().id == review.id
            and s.query(Review).one().resolution is None
        )
        assert (
            s.query(Outbox).count() == 0 and s.query(Lead).one().status == "OPTED_OUT"
        )
