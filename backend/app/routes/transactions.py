"""Transaction CRUD and summary routes for SpendWise."""

import re

import redis
from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..config import Settings, get_settings
from ..metrics import TRANSACTIONS_CREATED_TOTAL, TRANSACTIONS_DELETED_TOTAL
from ..models import (
    ALLOWED_CATEGORIES,
    DashboardSummaryResponse,
    DeleteResponse,
    TransactionCreate,
    TransactionListResponse,
    TransactionResponse,
    TransactionType,
)
from ..redis_client import get_redis
from ..repository import TransactionRepository

router = APIRouter(prefix="/api", tags=["Transactions"])

_CATEGORY_LOOKUP = {cat.lower(): cat for cat in ALLOWED_CATEGORIES}
_MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def get_repository(
    redis_client: redis.Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> TransactionRepository:
    """Build a TransactionRepository bound to the active Redis client."""
    return TransactionRepository(redis_client, prefix=settings.redis_key_prefix)


@router.get(
    "/categories",
    response_model=list[str],
    summary="List supported transaction categories",
)
def list_categories() -> list[str]:
    """Return the canonical list of supported transaction categories."""
    return list(ALLOWED_CATEGORIES)


@router.get("/summary", response_model=DashboardSummaryResponse, summary="Get dashboard summary")
def get_dashboard_summary(
    recent_limit: int = Query(default=5, ge=1, le=20),
    repo: TransactionRepository = Depends(get_repository),
) -> DashboardSummaryResponse:
    """Return total income, total expenses, balance, monthly summary, and recent entries."""
    return repo.get_summary(recent_limit=recent_limit)


@router.get(
    "/transactions",
    response_model=TransactionListResponse,
    summary="List and filter transactions",
)
def list_transactions(
    type: TransactionType | None = Query(default=None, description="Filter by income or expense"),
    category: str | None = Query(default=None, description="Filter by category name"),
    month: str | None = Query(default=None, description="Filter by month in YYYY-MM format"),
    limit: int | None = Query(default=None, ge=1, le=500),
    repo: TransactionRepository = Depends(get_repository),
) -> TransactionListResponse:
    """Return transactions sorted newest-first with optional type, category, and month filters."""
    canonical_category: str | None = None
    if category is not None and category.strip():
        canonical_category = _CATEGORY_LOOKUP.get(category.strip().lower())
        if canonical_category is None:
            allowed = ", ".join(ALLOWED_CATEGORIES)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Invalid category filter '{category}'. Allowed: {allowed}.",
            )

    if month is not None and month.strip():
        if not _MONTH_PATTERN.match(month.strip()):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Invalid month filter. Expected format YYYY-MM.",
            )
        month = month.strip()
    else:
        month = None

    items = repo.list_transactions(
        tx_type=type,
        category=canonical_category,
        month=month,
        limit=limit,
    )
    return TransactionListResponse(items=items, count=len(items))


@router.post(
    "/transactions",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new income or expense transaction",
)
def create_transaction(
    payload: TransactionCreate,
    repo: TransactionRepository = Depends(get_repository),
) -> TransactionResponse:
    """Validate and store a new transaction in Redis."""
    created = repo.create(payload)
    TRANSACTIONS_CREATED_TOTAL.labels(type=created.type).inc()
    return created


@router.delete(
    "/transactions/{tx_id}",
    response_model=DeleteResponse,
    summary="Delete a transaction by ID",
)
def delete_transaction(
    tx_id: str,
    repo: TransactionRepository = Depends(get_repository),
) -> DeleteResponse:
    """Delete an existing transaction and update summary totals."""
    deleted = repo.delete(tx_id)
    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction '{tx_id}' not found.",
        )
    TRANSACTIONS_DELETED_TOTAL.labels(type=deleted.type).inc()
    return DeleteResponse(deleted=True, id=tx_id)
