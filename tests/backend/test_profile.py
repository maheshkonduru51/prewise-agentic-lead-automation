import json
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.db import Base, Lead, Receipt, QualificationRecord, Outbox
from backend.domain import Instagram, Website
from backend.workflow import ingest, merge_profile


@pytest.fixture
def offline(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with patch(
        "socket.socket.connect", side_effect=AssertionError("Unexpected network")
    ):
        yield sessionmaker(engine, expire_on_commit=False)
    engine.dispose()


def test_c07_then_c34(offline):
    cases = {
        c["id"]: c["raw"]
        for c in json.loads(Path("cases.json").read_text(encoding="utf8"))
    }
    first = ingest(Website(**cases["C07"]), offline, version="v3_1")
    data = Instagram(**cases["C34"])
    second = ingest(data, offline, version="v3_1")
    assert second["id"] == first["id"] and second["duplicate"] and not second["replay"]
    assert second["profile"]["name"] == first["profile"]["name"] == "Demo 7"
    assert second["event_profile"]["name"] is None
    assert second["score"]["points"] == 45 and second["route"] == "follow-up"
    assert ingest(data, offline, version="v3_1")["replay"]
    with offline() as s:
        lead = s.query(Lead).one()
        assert lead.profile["name"] == "Demo 7" and lead.email == "demo7@example.com"
        assert s.query(Receipt).filter_by(key="website:C07").one().result == first
        assert (
            s.query(QualificationRecord)
            .filter_by(event_id=second["event"])
            .one()
            .profile["name"]
            is None
        )
        assert s.query(Receipt).count() == s.query(Outbox).count() == 2


@pytest.mark.parametrize("unknown", [None, "", "  ", "Unknown", "null", "N/A"])
def test_empty_fields(unknown):
    previous = dict(
        name="Mira",
        company="Kite",
        phone="12025550100",
        industry="Retail",
        location="Pune",
    )
    assert merge_profile(previous, dict(name=unknown, company=unknown)) == previous


def test_old_facts_do_not_score_new_event(offline):
    def submit(key, msg):
        return ingest(
            Website(event_id=key, email="demo@example.com", enquiry=msg),
            offline,
            version="v3_1",
        )

    submit("1", "I'm founder, need SEO next week budget USD 2500")
    r = submit("2", "Need SEO")
    assert (
        r["profile"]["budget"] == "USD 2500" and r["profile"]["timeline"] == "next week"
    )
    assert r["event_profile"]["budget"] is None and r["score"]["points"] == 45
    assert r["profile"]["budget_evidence"] is None
    denial = submit("3", "I am not the decision-maker")
    assert (
        denial["profile"]["decision_maker"] is False
        and denial["profile"]["authority"] is None
    )
