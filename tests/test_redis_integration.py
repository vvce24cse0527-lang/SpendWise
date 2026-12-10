"""Optional integration test against a live Redis server (e.g., WSL2 Redis).

Skipped by default during unit/CI runs unless SPENDWISE_RUN_LIVE_REDIS_TESTS=1 is set.
Uses an isolated test key prefix so developer data is never modified.
"""

import os
import uuid

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.redis_client import create_redis_client


@pytest.mark.skipif(
    os.getenv("SPENDWISE_RUN_LIVE_REDIS_TESTS") != "1",
    reason="Set SPENDWISE_RUN_LIVE_REDIS_TESTS=1 to run against live Redis.",
)
def test_live_redis_roundtrip_and_cleanup() -> None:
    prefix = f"spendwise_itest_{uuid.uuid4().hex[:8]}"
    settings = Settings(
        app_env="integration-test",
        redis_host=os.getenv("REDIS_HOST", "127.0.0.1"),
        redis_port=int(os.getenv("REDIS_PORT", "6379")),
        redis_db=int(os.getenv("REDIS_DB", "0")),
        redis_password=os.getenv("REDIS_PASSWORD") or None,
        redis_key_prefix=prefix,
    )
    client_redis = create_redis_client(settings)
    app = create_app(settings=settings, redis_client=client_redis)

    try:
        with TestClient(app) as api_client:
            health = api_client.get("/health")
            assert health.status_code == 200
            assert health.json()["redis"] == "connected"

            created = api_client.post(
                "/api/transactions",
                json={
                    "type": "expense",
                    "amount": 42.50,
                    "category": "Food",
                    "description": "Live Redis integration check",
                    "date": "2026-12-08",
                },
            )
            assert created.status_code == 201
            tx_id = created.json()["id"]

            summary = api_client.get("/api/summary").json()
            assert summary["total_expense"] == 42.5
            assert summary["balance"] == -42.5

            deleted = api_client.delete(f"/api/transactions/{tx_id}")
            assert deleted.status_code == 200
    finally:
        # Clean up only keys created under this test's unique prefix.
        keys = list(client_redis.scan_iter(match=f"{prefix}:*"))
        if keys:
            client_redis.delete(*keys)
        client_redis.close()
