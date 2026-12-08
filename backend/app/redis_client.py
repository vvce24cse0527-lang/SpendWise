"""Redis client factory and FastAPI dependency provider."""

import redis
from fastapi import Request

from .config import Settings


def create_redis_client(settings: Settings) -> redis.Redis:
    """Create a configured Redis client from application settings.

    Uses `decode_responses=True` so keys and hash values are returned as Python strings.
    """
    return redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=settings.redis_db,
        password=settings.redis_password or None,
        ssl=settings.redis_ssl,
        decode_responses=True,
        socket_connect_timeout=3,
        socket_timeout=3,
    )


def get_redis(request: Request) -> redis.Redis:
    """FastAPI dependency returning the active Redis client from app state."""
    return request.app.state.redis_client
