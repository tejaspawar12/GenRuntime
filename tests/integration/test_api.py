"""Integration tests for the FastAPI app (POST /generate, GET /health)."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> TestClient:
    from api.main import app
    return TestClient(app)


def test_health_returns_ok(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_generate_returns_response(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> None:
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    r = client.post("/generate", json={"prompt": "Hi"})
    assert r.status_code == 200
    data = r.json()
    assert "response" in data
    assert "model" in data
    assert "usage" in data
    assert "request_id" in data
    assert data["response"]  # mock returns "Hello from mock" by default


def test_generate_rejects_missing_prompt(client: TestClient) -> None:
    r = client.post("/generate", json={})
    assert r.status_code == 422  # validation error
    r2 = client.post("/generate", json={"prompt": 123})
    assert r2.status_code == 422


def test_ready_returns_200_when_mock(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> None:
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "mock")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json().get("status") == "ready"


def test_ready_returns_503_when_anthropic_no_key(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "anthropic")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    r = client.get("/ready")
    assert r.status_code == 503
    assert "not_ready" in r.json().get("status", "")
    assert "ANTHROPIC" in r.json().get("reason", "")


def test_ready_returns_503_when_openai_no_key(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    r = client.get("/ready")
    assert r.status_code == 503
    assert "not_ready" in r.json().get("status", "")
    assert "OPENAI" in r.json().get("reason", "")


def test_ready_returns_200_when_openai_compatible_configured(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "openai_compatible")
    monkeypatch.setenv("GENRUNTIME_BASE_URL", "http://localhost:1234/v1")
    monkeypatch.setenv("GENRUNTIME_MODEL", "local/llama")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json().get("status") == "ready"


def test_ready_returns_503_when_openai_compatible_no_base_url(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    monkeypatch.setenv("GENRUNTIME_PROVIDER", "openai_compatible")
    monkeypatch.setenv("GENRUNTIME_MODEL", "local/llama")
    monkeypatch.delenv("GENRUNTIME_BASE_URL", raising=False)
    r = client.get("/ready")
    assert r.status_code == 503
    assert "not_ready" in r.json().get("status", "")
    assert "GENRUNTIME_BASE_URL" in r.json().get("reason", "")


def test_metrics_returns_prometheus_text(client: TestClient) -> None:
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "genruntime_requests_total" in r.text or "genruntime_request_latency" in r.text
    assert r.headers.get("content-type", "").startswith("text/plain")
