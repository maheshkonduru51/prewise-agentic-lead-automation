"""Ephemeral stage hints for a single-process playground. Never store lead data."""

from collections import OrderedDict
from contextvars import ContextVar
from threading import Lock

request_id = ContextVar("request_id", default=None)
states = OrderedDict()
guard = Lock()
sink = ContextVar("progress_sink", default=None)


def stage(name, retrying=False):
    callback = sink.get()
    if callback:
        callback(name, retrying)
        return
    key = request_id.get()
    if not key:
        return
    from backend.coordination import enabled
    if enabled():
        from backend.db import Session
        from sqlalchemy import text
        from uuid import UUID
        try:
            key = str(UUID(key))
        except ValueError:
            return
        with Session.begin() as s:
            s.execute(text("""INSERT INTO workflow_progress (id,stage,retrying,updated_at)
                VALUES (:id,:stage,:retrying,clock_timestamp()) ON CONFLICT (id)
                DO UPDATE SET stage=EXCLUDED.stage,retrying=EXCLUDED.retrying,updated_at=EXCLUDED.updated_at"""),
                dict(id=key, stage=name, retrying=retrying))
        return
    with guard:
        states[key] = {"stage": name, "retrying": retrying}
        if len(states) > 256:
            states.popitem(last=False)


def get_progress(key):
    from backend.coordination import enabled
    if enabled():
        from backend.db import Session
        from sqlalchemy import text
        from uuid import UUID
        try:
            key = str(UUID(key))
        except ValueError:
            return {}
        with Session() as s:
            row = s.execute(text("SELECT stage,retrying FROM workflow_progress WHERE id=:id"), {"id": key}).mappings().first()
            return dict(row) if row else {}
    with guard:
        return states.get(key, {})
