"""C35 tests run against separate temporary SQLite files."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from pathlib import Path
import json
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend import workflow
from backend.db import (
    Base,
    Lead,
    Receipt,
    Outbox,
    Audit,
    FollowUp,
    Review,
    QualificationRecord,
    Activity,
)
from backend.domain import Website, Instagram

fixtures = {
    c["id"]: c["raw"] for c in json.loads(Path("cases.json").read_text(encoding="utf8"))
}
web = Website(**fixtures["C07"])
original = Instagram(**fixtures["C34"])
replay = Instagram(**fixtures["C35"])


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    engine = create_engine("sqlite:///" + (tmp_path / "test.db").as_posix())
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with (
        patch("socket.socket.connect", side_effect=AssertionError("network blocked")),
        patch.object(workflow, "process", wraps=workflow.process) as process,
        patch.object(workflow, "simulate", wraps=workflow.simulate) as simulate,
    ):
        yield factory, process, simulate
    engine.dispose()


def counts(f):
    with f() as s:
        return tuple(
            s.query(t).count()
            for t in (
                Lead,
                Receipt,
                QualificationRecord,
                FollowUp,
                Outbox,
                Audit,
                Review,
                Activity,
            )
        )


def send(f, x):
    return workflow.ingest(x, f, version="v3_1")


def test_exact(env):
    f, p, m = env
    assert fixtures["C34"] == fixtures["C35"]
    a = send(f, web)
    b = send(f, original)
    assert (
        a["id"] == b["id"] == 1
        and b["event"] == 2
        and b["duplicate"]
        and not b["replay"]
    )
    before = counts(f)
    for _ in range(6):
        assert send(f, replay) == dict(b, replay=True)
        assert counts(f) == before
    assert before[:7] == (1, 2, 2, 2, 2, 2, 0)
    assert p.call_count == m.call_count == 2
    with f() as s:
        assert s.query(Lead).one().profile["name"] == "Demo 7"
    print("C07+C34 then six replays", before)


def test_conflict(env):
    f, p, m = env
    send(f, web)
    b = send(f, original)
    changed = Instagram(
        sender=original.sender,
        event_id=original.event_id,
        message={"text": "Changed content demo7@example.com"},
    )
    for _ in range(2):
        with pytest.raises(HTTPException) as err:
            send(f, changed)
        assert err.value.status_code == 409
    assert counts(f)[:7] == (1, 2, 2, 2, 2, 3, 0)
    with f() as s:
        assert s.get(Receipt, 2).result == b
        audit = s.query(Audit).order_by(Audit.id.desc()).first()
        assert audit.detail["route"] == "event conflict" and audit.event_id == 2
        assert "Changed content" not in str(audit.detail)
    assert send(f, replay) == dict(b, replay=True)
    assert p.call_count == m.call_count == 2


def test_distinct(env):
    f, p, m = env
    first = send(f, original)
    second = send(f, original.model_copy(update={"event_id": "C34-distinct"}))
    assert (
        first["id"] == second["id"] == 1
        and second["duplicate"]
        and not second["replay"]
    )
    assert first["event"] != second["event"]
    assert counts(f)[:7] == (1, 2, 2, 2, 2, 2, 0)
    assert p.call_count == m.call_count == 2


def test_retry(env):
    f, p, m = env
    # Crash after provisional identity/activity writes but before delivery.
    with patch.object(workflow, "score", side_effect=RuntimeError("injected")):
        with pytest.raises(RuntimeError, match="injected"):
            send(f, original)
    assert counts(f) == (0, 1, 0, 0, 0, 0, 0, 0)
    with f() as s:
        assert s.query(Receipt).one().result is None
    result = send(f, replay)
    assert result["event"] == 1 and not result["replay"]
    assert send(f, replay) == dict(result, replay=True)
    assert counts(f)[:7] == (1, 1, 1, 1, 1, 1, 0)
    assert p.call_count == 2 and m.call_count == 1


def test_concurrent(env):
    f, p, m = env
    barrier = Barrier(8)

    def deliver(i):
        barrier.wait(timeout=15)
        return send(f, replay)

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(deliver, range(8)))
    assert sum(r["replay"] for r in results) == 7
    assert {(r["id"], r["event"]) for r in results} == {(1, 1)}
    assert counts(f)[:7] == (1, 1, 1, 1, 1, 1, 0)
    assert p.call_count == m.call_count == 1


@pytest.mark.parametrize(
    "message,state", [("STOP", "OPTED_OUT"), ("Need a human", "HANDED_OVER")]
)
def test_holds(env, message, state):
    f, p, m = env
    initial = send(f, original)
    hold = web.model_copy(update={"enquiry": message, "event_id": "hold"})
    assert send(f, hold)["status"] == state
    before = counts(f)
    assert send(f, replay) == dict(initial, replay=True)
    assert send(f, hold)["replay"]
    assert counts(f) == before
    with f() as s:
        assert s.query(Lead).one().status == state
    assert p.call_count == 2 and m.call_count == 1


def test_identity_conflict(env):
    f, p, m = env
    send(f, web.model_copy(update={"phone": "+12025550101"}))
    conflict = web.model_copy(update={"phone": "+12025550102", "event_id": "collision"})
    r = send(f, conflict)
    assert (
        r["reason"] == "identity conflict"
        and r["status"] == "HANDED_OVER"
        and r["id"] != 1
    )
    before = counts(f)
    assert send(f, conflict) == dict(r, replay=True)
    assert counts(f) == before and before[:7] == (2, 2, 2, 1, 1, 2, 1)
    assert p.call_count == 2 and m.call_count == 1
