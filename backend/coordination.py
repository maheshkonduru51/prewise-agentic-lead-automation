"""PostgreSQL coordination for serverless workers. Local mode keeps its existing locks."""
import hashlib
import json
import os
import time
from contextlib import contextmanager
from contextvars import ContextVar
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import text

from backend.db import Session

isolated = ContextVar("isolated_workflow", default=False)


def enabled():
    return not isolated.get() and (os.getenv("VERCEL") == "1" or os.getenv("PREWISE_SHARED_COORDINATION") == "true")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@contextmanager
def stop_signal(keys, operation):
    if not enabled() or not keys:
        yield
        return
    owner = digest((operation, str(uuid4())))
    hashes = [digest(k) for k in keys if k is not None]
    with Session.begin() as s:
        for key in hashes:
            s.execute(text("INSERT INTO workflow_stops (identity_hash, operation_hash) VALUES (:key,:owner) ON CONFLICT DO NOTHING"), {"key": key, "owner": owner})
    try:
        yield
    except BaseException:
        # Failed stop signals remain blocked for operator investigation.
        raise
    else:
        with Session.begin() as s:
            s.execute(text("DELETE FROM workflow_stops WHERE operation_hash=:owner"), {"owner": owner})


def has_stop(s, keys):
    if not enabled():
        return False
    hashes = [digest(k) for k in keys if k is not None]
    if not hashes:
        return False
    from sqlalchemy import bindparam
    query = text("SELECT 1 FROM workflow_stops WHERE identity_hash IN :keys LIMIT 1").bindparams(bindparam("keys", expanding=True))
    return s.execute(query, {"keys": hashes}).first() is not None


@contextmanager
def lease(s):
    if not enabled():
        yield
        return
    owner = str(uuid4())
    deadline = time.monotonic() + 8
    while not s.execute(text("SELECT pg_try_advisory_xact_lock(782410396)")).scalar():
        if time.monotonic() >= deadline:
            raise HTTPException(503, "Workflow busy; retry the same event")
        time.sleep(0.05)
    fence = s.execute(text("""INSERT INTO workflow_leases (name, owner, fence, expires_at)
        VALUES ('workflow', :owner, 1, clock_timestamp() + interval '240 seconds')
        ON CONFLICT (name) DO UPDATE SET owner=EXCLUDED.owner,
        fence=workflow_leases.fence+1, expires_at=EXCLUDED.expires_at RETURNING fence"""), {"owner": owner}).scalar_one()
    yield
    valid = s.execute(text("""SELECT 1 FROM workflow_leases WHERE name='workflow'
        AND owner=:owner AND fence=:fence AND expires_at > clock_timestamp()"""), {"owner": owner, "fence": fence}).first()
    if not valid:
        raise HTTPException(503, "Workflow lease expired; transaction rolled back")
