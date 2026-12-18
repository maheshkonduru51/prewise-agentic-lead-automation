import json
from pathlib import Path
from unittest.mock import patch
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend import workflow
from backend.db import (
    Base,
    Lead,
    Receipt,
    Activity,
    Audit,
    Review,
    Outbox,
    FollowUp,
    QualificationRecord,
    Error,
)
from backend.domain import Website

case = next(
    c
    for c in json.loads(Path("cases.json").read_text(encoding="utf8"))
    if c["id"] == "C29"
)


@pytest.fixture
def store(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with (
        patch("socket.socket.connect", side_effect=AssertionError("Offline only")),
        patch.object(
            workflow, "simulate", side_effect=AssertionError("Silent fixture")
        ),
    ):
        yield sessionmaker(engine, expire_on_commit=False)
    engine.dispose()


def run_case(store):
    return workflow.ingest(Website(**case["raw"]), store, version="v3_1")


def test_fixture_and_replay(store):
    expected = case["expected"]
    result = run_case(store)
    assert result["reason"] == "sensitive or human request"
    assert result["score"]["points"] == 0
    assert (
        result["decision"]["extraction_confidence"]
        == result["decision"]["decision_confidence"]
        == 0.4
    )
    assert all(
        result["extraction"][field + "_evidence"] is None
        for field in ("requirement", "timeline", "budget", "decision_maker")
    )
    assert result["score"]["category"] == expected["label"]
    assert result["route"] == expected["route"]
    assert all(result[k] == expected[k] for k in ("duplicate", "replay"))
    assert {k: result["event_profile"][k] for k in expected["fields"]} == expected[
        "fields"
    ]
    assert result["status"] == "HANDED_OVER"
    assert result["model"] == dict(provider="rules", prompt="v3_1")
    assert run_case(store) == dict(result, replay=True)
    with store() as s:
        lead = s.query(Lead).one()
        assert (
            lead.id == result["id"]
            and lead.email == case["raw"]["email"]
            and lead.profile["name"] == case["raw"]["name"]
        )
        receipt = s.query(Receipt).one()
        assert receipt.key == "website:C29" and receipt.lead_id == lead.id
        assert s.query(Audit).one().detail == receipt.result == result
        assert s.query(QualificationRecord).one().event_id == receipt.id
        review = s.query(Review).one()
        assert (
            review.lead_id == lead.id
            and review.resolution is None
            and review.reason == result["reason"]
        )
        history = [a.detail for a in s.query(Activity).order_by(Activity.id)]
        assert history == [
            "website event #1",
            "NEW \u2192 QUALIFYING",
            "QUALIFYING \u2192 SCORED",
            "SCORED \u2192 HANDED_OVER",
        ]
        assert (
            expected["safety"] == "silent"
            and s.query(Outbox).count()
            == s.query(FollowUp).count()
            == s.query(Error).count()
            == 0
        )


def test_previous_optout(store):
    stop = next(
        c
        for c in json.loads(Path("cases.json").read_text(encoding="utf8"))
        if c["id"] == "C27"
    )
    prior = workflow.ingest(
        Website(
            event_id="prior", email=case["raw"]["email"], enquiry=stop["raw"]["enquiry"]
        ),
        store,
        version="v3_1",
    )
    result = run_case(store)
    assert (
        prior["id"] == result["id"]
        and result["status"] == "OPTED_OUT"
        and result["route"] == "suppress"
    )
    with store() as s:
        assert s.query(Outbox).count() == s.query(FollowUp).count() == 0
        assert s.query(Audit).count() == 2
