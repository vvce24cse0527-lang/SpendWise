"""Tests for API health check and Prometheus metrics endpoints."""

import redis
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


class _BrokenRedis:
    """Stub Redis client that simulates a connection outage."""

    def ping(self) -> bool:
        raise redis.ConnectionError("Simulated Redis outage")

    def close(self) -> None:
        return None


def test_health_endpoint_healthy(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["redis"] == "connected"
    assert body["environment"] == "test"
    assert "timestamp" in body


def test_health_endpoint_degraded_when_redis_unavailable() -> None:
    app = create_app(settings=Settings(app_env="test"), redis_client=_BrokenRedis())  # type: ignore[arg-type]
    with TestClient(app) as broken_client:
        response = broken_client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["redis"] == "disconnected"


def test_metrics_endpoint_exposes_prometheus_format(client: TestClient) -> None:
    # Trigger one normal API call first so request counters are populated.
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]
    payload = response.text
    assert "spendwise_http_requests_total" in payload
    assert "spendwise_redis_up 1.0" in payload
    assert "spendwise_current_balance" in payload
