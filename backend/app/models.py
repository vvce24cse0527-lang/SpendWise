"""Pydantic request and response schemas for SpendWise."""

from datetime import date as DateType
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel, Field, field_validator

TransactionType = Literal["income", "expense"]

ALLOWED_CATEGORIES: tuple[str, ...] = (
    "Food",
    "Travel",
    "Shopping",
    "Education",
    "Bills",
    "Healthcare",
    "Salary",
    "Other",
)

_CATEGORY_LOOKUP = {cat.lower(): cat for cat in ALLOWED_CATEGORIES}


class TransactionCreate(BaseModel):
    """Schema for validating a new income or expense transaction."""

    type: TransactionType = Field(..., description="Transaction type: 'income' or 'expense'.")
    amount: Decimal = Field(
        ...,
        gt=Decimal("0"),
        le=Decimal("1000000000"),
        description="Positive monetary amount with up to 2 decimal places.",
    )
    category: str = Field(
        ...,
        description=f"One of: {', '.join(ALLOWED_CATEGORIES)}",
    )
    description: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Short human-readable description of the transaction.",
    )
    date: DateType = Field(..., description="Transaction date in YYYY-MM-DD format.")

    @field_validator("amount", mode="before")
    @classmethod
    def validate_amount(cls, value: object) -> Decimal:
        """Ensure amount is a valid finite number with at most 2 decimal places."""
        if isinstance(value, bool):
            raise ValueError("Amount must be a valid number.")
        try:
            dec = Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise ValueError("Amount must be a valid number.") from exc
        if not dec.is_finite():
            raise ValueError("Amount must be a finite number.")
        # Reject values with more than 2 fractional digits (e.g., 12.345).
        exponent = dec.as_tuple().exponent
        if isinstance(exponent, int) and exponent < -2:
            raise ValueError("Amount cannot have more than 2 decimal places.")
        return dec.quantize(Decimal("0.01"))

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        """Normalize category casing and enforce the allowed category list."""
        cleaned = value.strip()
        canonical = _CATEGORY_LOOKUP.get(cleaned.lower())
        if canonical is None:
            allowed = ", ".join(ALLOWED_CATEGORIES)
            raise ValueError(f"Invalid category '{value}'. Allowed categories: {allowed}.")
        return canonical

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        """Trim whitespace and reject blank descriptions."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Description cannot be empty or whitespace only.")
        return cleaned


class TransactionResponse(BaseModel):
    """Serialized transaction returned by the API."""

    id: str
    type: TransactionType
    amount: float
    category: str
    description: str
    date: DateType
    created_at: datetime


class TransactionListResponse(BaseModel):
    """Response wrapper for listing transactions."""

    items: list[TransactionResponse]
    count: int


class MonthlySummaryItem(BaseModel):
    """Aggregated income, expense, and net totals for a single YYYY-MM month."""

    month: str
    income: float
    expense: float
    net: float


class CategorySummaryItem(BaseModel):
    """Aggregated spending total for a single category."""

    category: str
    total: float
    count: int


class DashboardSummaryResponse(BaseModel):
    """Aggregated financial dashboard metrics."""

    total_income: float
    total_expense: float
    balance: float
    transaction_count: int
    recent_transactions: list[TransactionResponse]
    monthly_summary: list[MonthlySummaryItem]
    expense_by_category: list[CategorySummaryItem]


class DeleteResponse(BaseModel):
    """Confirmation returned after deleting a transaction."""

    deleted: bool
    id: str


class HealthResponse(BaseModel):
    """Health check status payload."""

    status: str
    redis: str
    environment: str
    timestamp: datetime
