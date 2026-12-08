"""Redis repository implementing SpendWise persistence and aggregation.

Key Schema (with default prefix `spendwise`):
- `spendwise:seq`                  (String)     Monotonic counter for same-day tie-breaking
- `spendwise:tx:{id}`              (Hash)       Full transaction record
- `spendwise:tx:by_date`           (Sorted Set) Transaction IDs ordered by date + sequence
- `spendwise:tx:type:{type}`       (Set)        Transaction IDs grouped by 'income' or 'expense'
- `spendwise:tx:cat:{category}`    (Set)        Transaction IDs grouped by category
- `spendwise:summary:totals`       (Hash)       Atomic integer-cent counters (`income_cents`,
                                                `expense_cents`, `count`)
"""

import uuid
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal

import redis

from .models import (
    CategorySummaryItem,
    DashboardSummaryResponse,
    MonthlySummaryItem,
    TransactionCreate,
    TransactionResponse,
    TransactionType,
)


def _to_cents(amount: Decimal) -> int:
    """Convert a 2-decimal-place Decimal amount into exact integer cents."""
    return int((amount * 100).to_integral_exact())


def _cents_to_float(cents: int) -> float:
    """Convert integer cents back to a 2-decimal-place float."""
    return float(Decimal(cents) / Decimal(100))


class TransactionRepository:
    """Encapsulates all Redis reads and writes for SpendWise transactions."""

    def __init__(self, client: redis.Redis, prefix: str = "spendwise") -> None:
        self.client = client
        self.prefix = prefix

    def _seq_key(self) -> str:
        return f"{self.prefix}:seq"

    def _tx_key(self, tx_id: str) -> str:
        return f"{self.prefix}:tx:{tx_id}"

    def _by_date_key(self) -> str:
        return f"{self.prefix}:tx:by_date"

    def _type_key(self, tx_type: str) -> str:
        return f"{self.prefix}:tx:type:{tx_type}"

    def _category_key(self, category: str) -> str:
        return f"{self.prefix}:tx:cat:{category}"

    def _totals_key(self) -> str:
        return f"{self.prefix}:summary:totals"

    def create(self, payload: TransactionCreate) -> TransactionResponse:
        """Persist a new transaction in Redis and update indexes and totals atomically."""
        tx_id = uuid.uuid4().hex[:12]
        now_utc = datetime.now(UTC)
        seq = self.client.incr(self._seq_key())

        # Score combines YYYYMMDD with a bounded sequence so newer entries on the same
        # date always sort ahead of older entries without exceeding 53-bit float precision.
        score = int(payload.date.strftime("%Y%m%d")) * 1_000_000 + (seq % 1_000_000)
        amount_cents = _to_cents(payload.amount)

        record = {
            "id": tx_id,
            "type": payload.type,
            "amount": f"{payload.amount:.2f}",
            "category": payload.category,
            "description": payload.description,
            "date": payload.date.isoformat(),
            "created_at": now_utc.isoformat(),
        }

        totals_field = "income_cents" if payload.type == "income" else "expense_cents"

        pipe = self.client.pipeline(transaction=True)
        pipe.hset(self._tx_key(tx_id), mapping=record)
        pipe.zadd(self._by_date_key(), {tx_id: score})
        pipe.sadd(self._type_key(payload.type), tx_id)
        pipe.sadd(self._category_key(payload.category), tx_id)
        pipe.hincrby(self._totals_key(), totals_field, amount_cents)
        pipe.hincrby(self._totals_key(), "count", 1)
        pipe.execute()

        return self._deserialize(record)

    def get_by_id(self, tx_id: str) -> TransactionResponse | None:
        """Fetch a single transaction by its ID, or return None if missing."""
        raw = self.client.hgetall(self._tx_key(tx_id))
        if not raw:
            return None
        return self._deserialize(raw)

    def list_transactions(
        self,
        tx_type: TransactionType | None = None,
        category: str | None = None,
        month: str | None = None,
        limit: int | None = None,
    ) -> list[TransactionResponse]:
        """List transactions sorted newest-first, with optional type/category/month filters."""
        ordered_ids: list[str] = self.client.zrevrange(self._by_date_key(), 0, -1)
        if not ordered_ids:
            return []

        allowed_ids: set[str] | None = None
        if tx_type and category:
            allowed_ids = set(
                self.client.sinter(self._type_key(tx_type), self._category_key(category))
            )
        elif tx_type:
            allowed_ids = set(self.client.smembers(self._type_key(tx_type)))
        elif category:
            allowed_ids = set(self.client.smembers(self._category_key(category)))

        if allowed_ids is not None:
            ordered_ids = [tx_id for tx_id in ordered_ids if tx_id in allowed_ids]

        if not ordered_ids:
            return []

        # Batch HGETALL calls in a single Redis pipeline to avoid N+1 round-trips.
        pipe = self.client.pipeline(transaction=False)
        for tx_id in ordered_ids:
            pipe.hgetall(self._tx_key(tx_id))
        raw_records: list[dict[str, str]] = pipe.execute()

        items: list[TransactionResponse] = []
        for raw in raw_records:
            if not raw:
                continue
            if month and not raw.get("date", "").startswith(month):
                continue
            items.append(self._deserialize(raw))
            if limit is not None and len(items) >= limit:
                break

        return items

    def delete(self, tx_id: str) -> TransactionResponse | None:
        """Delete a transaction and update Redis indexes and totals atomically.

        Returns the deleted transaction record, or None if it did not exist.
        """
        raw = self.client.hgetall(self._tx_key(tx_id))
        if not raw:
            return None

        tx = self._deserialize(raw)
        amount_cents = _to_cents(Decimal(raw["amount"]))
        totals_field = "income_cents" if tx.type == "income" else "expense_cents"

        pipe = self.client.pipeline(transaction=True)
        pipe.delete(self._tx_key(tx_id))
        pipe.zrem(self._by_date_key(), tx_id)
        pipe.srem(self._type_key(tx.type), tx_id)
        pipe.srem(self._category_key(tx.category), tx_id)
        pipe.hincrby(self._totals_key(), totals_field, -amount_cents)
        pipe.hincrby(self._totals_key(), "count", -1)
        pipe.execute()

        return tx

    def get_totals(self) -> tuple[float, float, float, int]:
        """Return (total_income, total_expense, balance, transaction_count) in O(1)."""
        raw_totals = self.client.hgetall(self._totals_key())
        income_cents = max(0, int(raw_totals.get("income_cents", 0)))
        expense_cents = max(0, int(raw_totals.get("expense_cents", 0)))
        count = max(0, int(raw_totals.get("count", 0)))
        balance_cents = income_cents - expense_cents
        return (
            _cents_to_float(income_cents),
            _cents_to_float(expense_cents),
            _cents_to_float(balance_cents),
            count,
        )

    def get_summary(self, recent_limit: int = 5) -> DashboardSummaryResponse:
        """Build full dashboard summary including totals, monthly breakdown, and categories."""
        total_income, total_expense, balance, tx_count = self.get_totals()
        all_items = self.list_transactions()

        monthly_buckets: dict[str, dict[str, int]] = defaultdict(
            lambda: {"income_cents": 0, "expense_cents": 0}
        )
        category_buckets: dict[str, dict[str, int]] = defaultdict(
            lambda: {"total_cents": 0, "count": 0}
        )

        for item in all_items:
            month_key = item.date.strftime("%Y-%m")
            cents = _to_cents(Decimal(str(item.amount)))
            if item.type == "income":
                monthly_buckets[month_key]["income_cents"] += cents
            else:
                monthly_buckets[month_key]["expense_cents"] += cents
                category_buckets[item.category]["total_cents"] += cents
                category_buckets[item.category]["count"] += 1

        monthly_summary = [
            MonthlySummaryItem(
                month=month_key,
                income=_cents_to_float(vals["income_cents"]),
                expense=_cents_to_float(vals["expense_cents"]),
                net=_cents_to_float(vals["income_cents"] - vals["expense_cents"]),
            )
            for month_key, vals in sorted(monthly_buckets.items())
        ]

        expense_by_category = [
            CategorySummaryItem(
                category=cat,
                total=_cents_to_float(vals["total_cents"]),
                count=vals["count"],
            )
            for cat, vals in sorted(
                category_buckets.items(),
                key=lambda pair: pair[1]["total_cents"],
                reverse=True,
            )
        ]

        return DashboardSummaryResponse(
            total_income=total_income,
            total_expense=total_expense,
            balance=balance,
            transaction_count=tx_count,
            recent_transactions=all_items[:recent_limit],
            monthly_summary=monthly_summary,
            expense_by_category=expense_by_category,
        )

    @staticmethod
    def _deserialize(raw: dict[str, str]) -> TransactionResponse:
        return TransactionResponse(
            id=raw["id"],
            type=raw["type"],  # type: ignore[arg-type]
            amount=float(Decimal(raw["amount"])),
            category=raw["category"],
            description=raw["description"],
            date=raw["date"],  # type: ignore[arg-type]
            created_at=raw["created_at"],  # type: ignore[arg-type]
        )
