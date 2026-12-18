"""Follow-up cap checks on the original synthetic cross-channel sequence."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import workflow
from backend.db import (
    Activity,
    Audit,
    Base,
    FollowUp,
    Lead,
    Outbox,
    QualificationRecord,
    Receipt,
    Review,
)
from backend.domain import Instagram, Website


@pytest.fixture
def capped_sequence(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    monkeypatch.setenv("MAX_FOLLOWUPS", "2")
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    cases = json.loads(Path("cases.json").read_text(encoding="utf8"))
    inputs = {
        c["id"]: (Instagram if c["source"] == "instagram" else Website)(**c["raw"])
        for c in cases
        if c["id"] in ("C07", "C34", "C35", "C36")
    }

    def submit(data):
        return workflow.ingest(data, factory, version="v3_1")

    with (
        patch("socket.socket.connect", side_effect=AssertionError("offline")),
        patch.object(workflow, "simulate", wraps=workflow.simulate) as delivery,
    ):
        first, second, replay = (submit(inputs[k]) for k in ("C07", "C34", "C35"))
        assert first["id"] == second["id"]
        assert first["route"] == second["route"] == "follow-up"
        assert replay == dict(second, replay=True)
        assert all(r["profile"]["name"] == "Demo 7" for r in (first, second, replay))
        assert delivery.call_count == 2
        yield factory, submit, delivery, inputs["C36"], first["id"]
    engine.dispose()


def test_c36_processed_once_without_third_send(capped_sequence):
    factory, submit, delivery, third, lead_id = capped_sequence
    result = submit(third)
    assert result["id"] == lead_id and result["duplicate"] and not result["replay"]
    assert (result["score"]["points"], result["score"]["category"]) == (45, "WARM")
    assert (result["route"], result["status"]) == ("cap", "SCORED")
    assert submit(third) == dict(result, replay=True)
    assert delivery.call_count == 2
    with factory() as s:
        lead = s.query(Lead).one()
        assert lead.profile["name"] == result["profile"]["name"] == "Demo 7"
        assert result["event_profile"]["name"] == "Demo 36"
        assert (
            s.query(QualificationRecord)
            .filter_by(event_id=result["event"])
            .one()
            .profile["name"]
            == "Demo 36"
        )
        audit = s.query(Audit).filter_by(event_id=result["event"]).one().detail
        assert audit["decision"]["name_conflict"] is True
        assert "saved name was retained" in audit["decision"]["explanation"]
        assert (
            s.query(Activity)
            .filter(Activity.detail.contains("Submitted name differs"))
            .count()
            == 1
        )
        receipts = s.query(Receipt).order_by(Receipt.id).all()
        assert [r.key for r in receipts] == [
            "website:C07",
            "instagram:C34",
            "website:C36",
        ]
        assert all(r.lead_id == lead.id for r in receipts)
        assert s.query(QualificationRecord).count() == s.query(Audit).count() == 3
        assert (
            s.query(Audit).filter_by(event_id=result["event"]).one().detail["route"]
            == "cap"
        )
        assert s.query(FollowUp).count() == s.query(Outbox).count() == 2
        assert all(
            o.state == "simulated"
            and o.booking is None
            and o.event_id != result["event"]
            for o in s.query(Outbox)
        )
        assert s.query(Review).count() == 0
        print(
            lead.id,
            lead.profile["name"],
            [(r.id, r.key, r.result["route"]) for r in receipts],
        )


def test_cap_also_blocks_consultation_and_is_customer_specific(capped_sequence):
    factory, submit, delivery, third, lead_id = capped_sequence
    hot = third.model_copy(
        update={"event_id": "hot-3", "enquiry": "I am founder, need SEO today"}
    )
    result = submit(hot)
    assert result["score"]["category"] == "HOT" and result["route"] == "cap"
    assert delivery.call_count == 2
    other = submit(
        third.model_copy(update={"event_id": "other", "email": "other@example.com"})
    )
    assert other["id"] != lead_id and other["route"] == "follow-up"
    with factory() as s:
        assert s.query(Outbox).filter_by(lead_id=lead_id).count() == 2
        assert s.query(Outbox).filter_by(lead_id=other["id"]).count() == 1


@pytest.mark.parametrize("name", ["demo  7", " DEMO 7 ", "Unknown", None])
def test_equivalent_or_absent_name_is_not_a_conflict(capped_sequence, name):
    _, submit, _, third, _ = capped_sequence
    result = submit(third.model_copy(update={"name": name}))
    assert result["profile"]["name"] == "Demo 7"
    assert not result["decision"].get("name_conflict")


def test_fill_missing_name():
    assert (
        workflow.merge_profile({"name": None}, {"name": "Demo 7"})["name"] == "Demo 7"
    )
