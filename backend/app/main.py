"""FastAPI application entry point for SpendWise."""

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import redis
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import Settings, get_settings
from .metrics import (
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_TOTAL,
    normalize_metrics_path,
)
from .redis_client import create_redis_client
from .routes import health, transactions

logger = logging.getLogger("spendwise")


def create_app(
    settings: Settings | None = None,
    redis_client: redis.Redis | None = None,
) -> FastAPI:
    """Application factory supporting both production startup and test injection."""
    active_settings = settings or get_settings()

    logging.basicConfig(
        level=getattr(logging, active_settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if redis_client is not None:
            app.state.redis_client = redis_client
            owns_client = False
        else:
            app.state.redis_client = create_redis_client(active_settings)
            owns_client = True
        try:
            yield
        finally:
            if owns_client and hasattr(app.state, "redis_client"):
                app.state.redis_client.close()

    app = FastAPI(
        title=active_settings.app_name,
        version="1.0.0",
        description="SpendWise personal expense tracker API backed by Redis.",
        lifespan=lifespan,
    )

    if settings is not None:
        app.dependency_overrides[get_settings] = lambda: active_settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.middleware("http")
    async def record_request_metrics(request: Request, call_next):
        start = time.perf_counter()
        method = request.method
        normalized_path = normalize_metrics_path(request.url.path)
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            elapsed = time.perf_counter() - start
            HTTP_REQUESTS_TOTAL.labels(
                method=method,
                path=normalized_path,
                status_code=str(status_code),
            ).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=method,
                path=normalized_path,
            ).observe(elapsed)

    @app.exception_handler(redis.RedisError)
    async def handle_redis_error(request: Request, exc: redis.RedisError) -> JSONResponse:
        # Log internally without leaking connection details or credentials to callers.
        logger.error("Redis operation failed on %s: %s", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Database service is temporarily unavailable."},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s", request.url.path, exc_info=exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An unexpected internal error occurred."},
        )

    app.include_router(health.router)
    app.include_router(transactions.router)

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {"service": active_settings.app_name, "health": "/health", "docs": "/docs"}

    return app


app = create_app()
