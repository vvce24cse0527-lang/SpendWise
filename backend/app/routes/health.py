"""Health check and Prometheus metrics endpoints."""

from datetime import UTC, datetime

import redis
from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from ..config import Settings, get_settings
from ..metrics import (
    CURRENT_BALANCE_GAUGE,
    REDIS_UP,
    TOTAL_EXPENSE_GAUGE,
    TOTAL_INCOME_GAUGE,
    TRANSACTION_COUNT_GAUGE,
)
from ..models import HealthResponse
from ..redis_client import get_redis
from ..repository import TransactionRepository

router = APIRouter(tags=["Observability"])


@router.get("/health", response_model=HealthResponse, summary="Check API and Redis health")
def health_check(
    redis_client: redis.Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> HealthResponse | JSONResponse:
    """Verify FastAPI is responsive and Redis responds to PING."""
    now = datetime.now(UTC)
    try:
        is_alive = bool(redis_client.ping())
    except redis.RedisError:
        REDIS_UP.set(0)
        payload = HealthResponse(
            status="degraded",
            redis="disconnected",
            environment=settings.app_env,
            timestamp=now,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(mode="json"),
        )

    REDIS_UP.set(1 if is_alive else 0)
    return HealthResponse(
        status="healthy" if is_alive else "degraded",
        redis="connected" if is_alive else "disconnected",
        environment=settings.app_env,
        timestamp=now,
    )


@router.get("/metrics", include_in_schema=False)
def prometheus_metrics(
    request: Request,
    redis_client: redis.Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Expose Prometheus metrics including live Redis status and financial summary gauges."""
    try:
        redis_client.ping()
        REDIS_UP.set(1)
        repo = TransactionRepository(redis_client, prefix=settings.redis_key_prefix)
        total_income, total_expense, balance, tx_count = repo.get_totals()
        TOTAL_INCOME_GAUGE.set(total_income)
        TOTAL_EXPENSE_GAUGE.set(total_expense)
        CURRENT_BALANCE_GAUGE.set(balance)
        TRANSACTION_COUNT_GAUGE.set(tx_count)
    except redis.RedisError:
        REDIS_UP.set(0)

    _ = request  # Request kept in signature for clarity if middleware inspects state
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
