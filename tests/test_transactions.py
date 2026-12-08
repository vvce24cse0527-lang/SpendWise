"""Tests for adding, listing, filtering, and deleting SpendWise transactions."""

from fastapi.testclient import TestClient


def test_add_income_transaction(client: TestClient) -> None:
    payload = {
        "type": "income",
        "amount": 3500.50,
        "category": "Salary",
        "description": "Monthly internship stipend",
        "date": "2026-12-01",
    }
    response = client.post("/api/transactions", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["id"]
    assert data["type"] == "income"
    assert data["amount"] == 3500.5
    assert data["category"] == "Salary"
    assert data["description"] == "Monthly internship stipend"
    assert data["date"] == "2026-12-01"


def test_add_expense_transaction(client: TestClient) -> None:
    payload = {
        "type": "expense",
        "amount": 245.75,
        "category": "Food",
        "description": "Weekly groceries",
        "date": "2026-12-02",
    }
    response = client.post("/api/transactions", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "expense"
    assert data["amount"] == 245.75
    assert data["category"] == "Food"


def test_list_and_filter_transactions(client: TestClient) -> None:
    entries = [
        {
            "type": "income",
            "amount": 2000,
            "category": "Salary",
            "description": "Part-time pay",
            "date": "2026-11-28",
        },
        {
            "type": "expense",
            "amount": 120,
            "category": "Food",
            "description": "Campus lunch",
            "date": "2026-12-01",
        },
        {
            "type": "expense",
            "amount": 450,
            "category": "Travel",
            "description": "Train ticket",
            "date": "2026-12-03",
        },
        {
            "type": "expense",
            "amount": 80,
            "category": "Food",
            "description": "Coffee and snacks",
            "date": "2026-12-04",
        },
    ]
    for entry in entries:
        res = client.post("/api/transactions", json=entry)
        assert res.status_code == 201

    all_res = client.get("/api/transactions")
    assert all_res.status_code == 200
    all_body = all_res.json()
    assert all_body["count"] == 4
    # Sorted newest-first by date
    assert [item["date"] for item in all_body["items"]] == [
        "2026-12-04",
        "2026-12-03",
        "2026-12-01",
        "2026-11-28",
    ]

    food_res = client.get("/api/transactions", params={"type": "expense", "category": "Food"})
    assert food_res.status_code == 200
    food_body = food_res.json()
    assert food_body["count"] == 2
    assert all(
        item["category"] == "Food" and item["type"] == "expense" for item in food_body["items"]
    )

    nov_res = client.get("/api/transactions", params={"month": "2026-11"})
    assert nov_res.status_code == 200
    assert nov_res.json()["count"] == 1
    assert nov_res.json()["items"][0]["description"] == "Part-time pay"


def test_delete_transaction_and_not_found(client: TestClient) -> None:
    created = client.post(
        "/api/transactions",
        json={
            "type": "expense",
            "amount": 99.99,
            "category": "Education",
            "description": "DevOps textbook",
            "date": "2026-12-05",
        },
    ).json()

    del_res = client.delete(f"/api/transactions/{created['id']}")
    assert del_res.status_code == 200
    assert del_res.json() == {"deleted": True, "id": created["id"]}

    list_res = client.get("/api/transactions")
    assert list_res.json()["count"] == 0

    missing_res = client.delete(f"/api/transactions/{created['id']}")
    assert missing_res.status_code == 404
