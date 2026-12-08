"""Shared Pytest fixtures using an isolated in-memory fakeredis instance."""

import sys
from collections.abc import Generator
from pathlib import Path

import fakeredis
import pytest
from fastapi.testclient import TestClient

# Ensure `backend/` is importable when pytest is launched from repo root or backend/.
BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def fake_redis() -> Generator[fakeredis.FakeRedis, None, None]:
    """Provide a clean FakeRedis client per test."""
    client = fakeredis.FakeRedis(decode_responses=True)
    yield client
    client.flushall()
    client.close()


@pytest.fixture()
def client(fake_redis: fakeredis.FakeRedis) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to FakeRedis."""
    test_settings = Settings(app_env="test", redis_key_prefix="spendwise_test")
    app = create_app(settings=test_settings, redis_client=fake_redis)
    with TestClient(app) as test_client:
        yield test_client
