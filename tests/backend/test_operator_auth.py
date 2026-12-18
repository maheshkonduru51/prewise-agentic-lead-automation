import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend import operator_auth
from backend.api import app


def test_production_requires_operator_for_records(monkeypatch):
    monkeypatch.setenv("PREWISE_ENV", "production")
    client = TestClient(app)
    for path in ("/api/v1/state", "/api/v1/leads/1", "/api/v1/source-setup/crm", "/api/v1/evaluation/benchmark"):
        assert client.get(path).status_code == 401
    assert client.post("/api/v1/ingest/replay/C01", json={}).status_code == 401


def test_operator_allowlist(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "test-key")
    monkeypatch.setenv("OPERATOR_USER_IDS", "allowed")
    monkeypatch.setattr(operator_auth, "auth_request", lambda *a, **k: {"id": "other", "email_confirmed_at": "now"})
    with pytest.raises(HTTPException) as error:
        operator_auth.verify_operator("token")
    assert error.value.status_code == 403
    monkeypatch.setattr(operator_auth, "auth_request", lambda *a, **k: {"id": "allowed", "email_confirmed_at": "now"})
    assert operator_auth.verify_operator("token")["id"] == "allowed"


def test_missing_configuration_fails_closed(monkeypatch):
    monkeypatch.delenv("OPERATOR_USER_IDS", raising=False)
    with pytest.raises(HTTPException) as error:
        operator_auth.verify_operator("token")
    assert error.value.status_code == 503
