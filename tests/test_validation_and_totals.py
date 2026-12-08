"""Tests for input validation, totals accuracy, balance math, and monthly summary."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    "bad_payload",
    [
        # Negative amount
        {
            "type": "expense",
            "amount": -50,
            "category": "Food",
            "description": "Invalid negative",
            "date": "2026-12-01",
        },
        # Zero amount
        {
            "type": "income",
            "amount": 0,
            "category": "Salary",
            "description": "Zero amount",
            "date": "2026-12-01",
        },
        # Too many decimal places
        {
            "type": "expense",
            "amount": 10.123,
            "category": "Food",
            "description": "Three decimals",
            "date": "2026-12-01",
        },
        # Invalid type
        {
            "type": "transfer",
            "amount": 100,
            "category": "Other",
            "description": "Bad type",
            "date": "2026-12-01",
        },
        # Unsupported category
        {
            "type": "expense",
            "amount": 25,
            "category": "Gambling",
            "description": "Bad category",
            "date": "2026-12-01",
        },
        # Whitespace-only description
        {
            "type": "expense",
            "amount": 25,
            "category": "Food",
            "description": "   ",
            "date": "2026-12-01",
        },
        # Invalid date
        {
            "type": "expense",
            "amount": 25,
            "category": "Food",
            "description": "Bad date",
            "date": "2026-13-45",
        },
    ],
)
def test_input_validation_rejects_invalid_transactions(
    client: TestClient, bad_payload: dict
) -> None:
    response = client.post("/api/transactions", json=bad_payload)
    assert response.status_code == 422


def test_income_expense_totals_balance_and_monthly_summary(client: TestClient) -> None:
    transactions = [
        {
            "type": "income",
            "amount": 5000.25,
            "category": "Salary",
            "description": "November salary",
            "date": "2026-11-01",
        },
        {
            "type": "expense",
            "amount": 1200.10,
            "category": "Bills",
            "description": "Rent",
            "date": "2026-11-05",
        },
        {
            "type": "income",
            "amount": 500.00,
            "category": "Other",
            "description": "Freelance project",
            "date": "2026-12-02",
        },
        {
            "type": "expense",
            "amount": 300.15,
            "category": "Healthcare",
            "description": "Clinic visit",
            "date": "2026-12-04",
        },
        {
            "type": "expense",
            "amount": 199.90,
            "category": "Shopping",
            "description": "Winter jacket",
            "date": "2026-12-06",
        },
    ]

    created_ids = []
    for item in transactions:
        res = client.post("/api/transactions", json=item)
        assert res.status_code == 201
        created_ids.append(res.json()["id"])

    summary_res = client.get("/api/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()

    # 5000.25 + 500.00 = 5500.25
    # 1200.10 + 300.15 + 199.90 = 1700.15
    # balance = 3800.10
    assert summary["total_income"] == 5500.25
    assert summary["total_expense"] == 1700.15
    assert summary["balance"] == 3800.10
    assert summary["transaction_count"] == 5
    assert len(summary["recent_transactions"]) == 5

    monthly = {row["month"]: row for row in summary["monthly_summary"]}
    assert monthly["2026-11"] == {
        "month": "2026-11",
        "income": 5000.25,
        "expense": 1200.10,
        "net": 3800.15,
    }
    assert monthly["2026-12"] == {
        "month": "2026-12",
        "income": 500.0,
        "expense": 500.05,
        "net": -0.05,
    }

    # Delete the Shopping expense (199.90) and verify totals recalculate accurately
    del_res = client.delete(f"/api/transactions/{created_ids[-1]}")
    assert del_res.status_code == 200

    updated = client.get("/api/summary").json()
    assert updated["total_income"] == 5500.25
    assert updated["total_expense"] == 1500.25
    assert updated["balance"] == 4000.0
    assert updated["transaction_count"] == 4


def test_invalid_filter_parameters_return_422(client: TestClient) -> None:
    assert client.get("/api/transactions", params={"category": "NonExistent"}).status_code == 422
    assert client.get("/api/transactions", params={"month": "12-2026"}).status_code == 422
    assert client.get("/api/transactions", params={"type": "other"}).status_code == 422
