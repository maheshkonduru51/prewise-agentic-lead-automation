"""Opt-in integration tests against the isolated reviewer tables in PostgreSQL."""
import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.skipif(os.getenv("PREWISE_REVIEWER_PG_TEST") != "true",
                                reason="Requires authorized PostgreSQL integration environment")


def test_reviewer_session_isolation():
    from backend.api import app
    from backend.providers import ProviderManager
    headers = {"X-Reviewer-Request": "1"}
    with TestClient(app) as first, TestClient(app) as second:
        assert first.post("/api/demo/session", headers=headers, json={}).status_code == 200
        assert second.post("/api/demo/session", headers=headers, json={}).status_code == 200
        assert first.post("/api/demo/run", headers=headers, json={"sample_id": "unknown"}).status_code == 422
        assert first.post("/api/demo/run", headers=headers, json={"sample_id": "hot", "email": "real@example.com"}).status_code == 422
        assert first.post("/api/demo/run", headers=headers, content=b"x"*2049).status_code == 413
        run = first.post("/api/demo/run", headers=headers, json={"sample_id": "sensitive"}).json()["id"]
        with patch.object(ProviderManager, "qualify", side_effect=AssertionError("Guardrail must avoid inference")) as provider:
            result = first.post(f"/api/demo/runs/{run}/execute", headers=headers, json={})
        assert result.status_code == 200, result.text
        assert result.json()["state"] == "complete", result.json()
        assert result.json()["result"]["model"]["provider"] == "rules"
        provider.assert_not_called()
        assert second.get(f"/api/demo/runs/{run}").status_code == 404
        assert second.get("/api/demo/evaluations").json() == []
        assert first.post(f"/api/demo/runs/{run}/execute", headers=headers, json={}).status_code == 409


def test_privileged_routes_require_operator():
    from backend.api import app
    with patch("backend.api.production", return_value=True), TestClient(app) as client:
        assert client.get("/api/v1/state").status_code == 401
        assert client.post("/api/v1/leads/1/CLOSED").status_code == 401
        assert client.get("/api/v1/leads/1").status_code == 401
