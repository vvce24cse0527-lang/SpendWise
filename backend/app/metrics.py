"""Prometheus instrumentation for SpendWise API and business metrics."""

from prometheus_client import Counter, Gauge, Histogram

HTTP_REQUESTS_TOTAL = Counter(
    "spendwise_http_requests_total",
    "Total number of HTTP requests handled by SpendWise API.",
    ["method", "path", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "spendwise_http_request_duration_seconds",
    "HTTP request latency in seconds.",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)

TRANSACTIONS_CREATED_TOTAL = Counter(
    "spendwise_transactions_created_total",
    "Total number of transactions created.",
    ["type"],
)

TRANSACTIONS_DELETED_TOTAL = Counter(
    "spendwise_transactions_deleted_total",
    "Total number of transactions deleted.",
    ["type"],
)

REDIS_UP = Gauge(
    "spendwise_redis_up",
    "Whether the Redis primary datastore is reachable (1 = up, 0 = down).",
)

TOTAL_INCOME_GAUGE = Gauge(
    "spendwise_total_income",
    "Current total recorded income.",
)

TOTAL_EXPENSE_GAUGE = Gauge(
    "spendwise_total_expense",
    "Current total recorded expenses.",
)

CURRENT_BALANCE_GAUGE = Gauge(
    "spendwise_current_balance",
    "Current net balance (total income minus total expenses).",
)

TRANSACTION_COUNT_GAUGE = Gauge(
    "spendwise_transactions_active_count",
    "Current number of stored transactions.",
)


def normalize_metrics_path(raw_path: str) -> str:
    """Collapse dynamic transaction IDs so Prometheus label cardinality stays bounded."""
    if raw_path.startswith("/api/transactions/") and len(raw_path) > len("/api/transactions/"):
        return "/api/transactions/{tx_id}"
    return raw_path
