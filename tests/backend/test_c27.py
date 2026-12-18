"""No external transports or persistent stores. C27 and linked-channel regressions."""

import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Event
from unittest.mock import patch
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend import workflow, api
from backend.db import Base, Lead, Activity, Receipt, Audit, Outbox, FollowUp, Review, Error
from backend.domain import Website, Instagram, CRM, transition

stop = Website(
    **next(
        c["raw"]
        for c in json.loads(Path("cases.json").read_text(encoding="utf8"))
        if c["id"] == "C27"
    )
)
hot = "I am founder, need SEO today budget USD 2500"


def web(key, text="Need SEO", mail=stop.email):
    return Website(event_id=key, enquiry=text, email=mail)


def dm(key, text="Need SEO", mail=stop.email, sender="ig27"):
    return Instagram(event_id=key, sender=sender, message={"text": text + " " + mail})


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    engine = create_engine("sqlite:///" + (tmp_path / "isolated.db").as_posix())
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(api, "Session", factory)
    with patch("socket.socket.connect", side_effect=AssertionError("offline")):
        yield factory
    engine.dispose()


def send(store, data):
    return workflow.ingest(data, store, version="v3_1")


@pytest.mark.parametrize(
    "unsubscribe,buy",
    [(stop, dm("ig-buy", hot)), (dm("ig-stop", "Unsubscribe"), web("buy", hot))],
)
def test_cross_source(store, unsubscribe, buy):
    first = send(store, unsubscribe)
    assert first["route"] == "suppress"
    with patch.object(workflow, "simulate") as dispatch:
        for data in (
            buy,
            web("warm"),
            CRM(crm_id="27", event_id="crm-buy", email=stop.email, enquiry=hot),
        ):
            r = send(store, data)
            assert (
                r["id"] == first["id"] == 1
                and r["status"] == "OPTED_OUT"
                and r["route"] == "suppress"
            )
        dispatch.assert_not_called()
    with store() as s:
        assert s.query(Lead).one().status == "OPTED_OUT"
        assert all(e.lead_id == 1 for e in s.query(Receipt))
        assert s.query(Audit).count() == s.query(Receipt).count() == 4
        assert s.query(Outbox).count() == s.query(FollowUp).count() == 0
        print(unsubscribe.event_id, [e.key for e in s.query(Receipt)], first["id"])


@pytest.mark.parametrize(
    "state", ["pending", "queued", "processing", "scheduled", "failed"]
)
def test_cancel_and_stale_worker(store, state):
    # Interrupt dispatch so a real workflow-created follow-up exists without delivery.
    with patch.object(workflow, "simulate", side_effect=TimeoutError):
        first = send(store, dm("start", hot if state == "scheduled" else "Need SEO"))
    assert first["route"] == "delivery failed"
    with store.begin() as s:
        row = s.query(Outbox).one()
        row.state = state
        if state == "scheduled":
            row.booking = "scheduled"
        assert s.query(FollowUp).count() == 1
    with store() as worker:
        stale = worker.query(Outbox).one()
        assert stale.state == state
        assert send(store, stop)["id"] == first["id"]
        with patch.object(workflow, "simulate") as simulate:
            assert not workflow.dispatch(worker, stale.id)
            simulate.assert_not_called()
    with store() as s:
        row = s.query(Outbox).one()
        assert row.state == "suppressed"
        if state == "scheduled":
            assert row.booking == "suppressed"
        assert s.query(Error).one().state == "suppressed"
        assert s.query(FollowUp).count() == 1
        assert (
            s.query(Activity)
            .filter(Activity.detail.contains("suppressed by consent"))
            .count()
            == 1
        )
        assert s.query(Audit).count() == 2


def test_repeat_and_history(store):
    before = dm("first")
    initial = send(store, before)
    suppressed = send(store, stop)
    for _ in range(4):
        assert send(store, stop) == dict(suppressed, replay=True)
        assert send(store, before) == dict(initial, replay=True)
    with store() as s:
        assert s.query(Lead).one().status == "OPTED_OUT"
        assert s.query(Outbox).one().state == "simulated"
        assert s.query(Receipt).count() == s.query(Audit).count() == 2
        assert s.query(FollowUp).count() == 1
        assert (
            s.query(Activity).filter(Activity.detail.contains("OPTED_OUT")).count() == 1
        )


def test_other_customer(store):
    send(store, stop)
    result = send(store, dm("other", mail="other@example.com", sender="different"))
    assert result["id"] == 2 and result["route"] == "follow-up"


def test_support_and_no_automatic_reconsent(store):
    send(store, stop)
    assert send(store, dm("help", "I need a human"))["route"] == "suppress"
    assert send(store, web("yes", "I consent again. " + hot))["route"] == "suppress"
    with store() as s:
        assert s.query(Review).one().lead_id == 1
        assert s.query(Lead).one().status == "OPTED_OUT"
        assert s.query(Outbox).count() == 0
    with pytest.raises(ValueError):
        transition("OPTED_OUT", "NEW")


def test_followup_in_flight(store, monkeypatch):
    entered, waiting = Event(), Event()
    original = workflow.register_stop
    original_dispatch = workflow.dispatch

    @contextmanager
    def announce(keys):
        with original(keys):
            if keys:
                waiting.set()
            yield

    def pause(s, row_id):
        entered.set()
        assert waiting.wait(5)
        return original_dispatch(s, row_id)

    monkeypatch.setattr(workflow, "register_stop", announce)
    monkeypatch.setattr(workflow, "dispatch", pause)
    with (
        patch.object(workflow, "simulate") as simulate,
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        one = pool.submit(send, store, dm("racing"))
        assert entered.wait(5)
        two = pool.submit(send, store, stop)
        assert one.result()["route"] == "suppress"
        assert two.result()["status"] == "OPTED_OUT"
        simulate.assert_not_called()
    with store() as s:
        assert s.query(Outbox).one().state == "suppressed"
        assert s.query(Audit).count() == 2


def test_operator_optout_after_consultation_offer(store):
    send(store, web("offer", hot))
    api.update(1, "OPTED_OUT")
    with store() as s:
        assert s.query(Outbox).one().booking == "suppressed"
        assert s.query(Outbox).one().state == "simulated"
    assert send(store, dm("later", hot))["route"] == "suppress"


def test_never_dispatched_queue(store):
    # Hold the workflow immediately after enqueue, before transport or consent checks.
    with (
        patch.object(workflow, "dispatch", return_value=False),
        patch.object(workflow, "simulate") as transport,
    ):
        send(store, dm("queued-only"))
        with store() as s:
            pending = s.query(Outbox).one()
            assert pending.state == "queued" and s.query(FollowUp).count() == 1
            key = pending.id
        send(store, stop)
        with store.begin() as s:
            assert not workflow.dispatch(s, key)
            assert s.query(Outbox).one().state == "suppressed"
            assert (
                s.query(FollowUp).join(Outbox).filter(Outbox.state == "queued").count()
                == 0
            )
        transport.assert_not_called()


def test_phone_match_and_independent_final_gate(store):
    opt = Website(
        event_id="phone-stop", enquiry="Unsubscribe", phone="+1 (202) 555-0101"
    )
    send(store, opt)
    incoming = Instagram(
        sender="phone-dm",
        event_id="phone-event",
        message={"text": hot + " 12025550101"},
    )
    assert send(store, incoming)["id"] == 1
    with store.begin() as s:
        assert (
            s.query(Lead).one().status == "OPTED_OUT" and s.query(Outbox).count() == 0
        )
        # Inject a late queue entry after cancellation to isolate the final check.
        row = Outbox(lead_id=1, event_id=2, message="synthetic", state="queued")
        s.add(row)
        s.flush()
        with patch.object(workflow, "simulate") as transport:
            assert not workflow.dispatch(s, row.id)
            assert row.state == "suppressed"
            transport.assert_not_called()
