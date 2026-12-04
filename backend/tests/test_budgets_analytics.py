import pytest
from httpx import AsyncClient


async def register(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Budget Tester",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 200
    return client.cookies["csrf_token"]


async def create_category(
    client: AsyncClient,
    csrf: str,
    name: str,
    category_type: str,
) -> str:
    response = await client.post(
        "/api/v1/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": name, "type": category_type},
    )
    assert response.status_code == 201
    return response.json()["id"]


async def create_transaction(
    client: AsyncClient,
    csrf: str,
    category_id: str,
    amount: str,
    transaction_type: str,
    transaction_date: str,
) -> None:
    response = await client.post(
        "/api/v1/transactions",
        headers={"X-CSRF-Token": csrf},
        json={
            "type": transaction_type,
            "amount_rupees": amount,
            "category_id": category_id,
            "transaction_date": transaction_date,
            "title": f"{transaction_type} entry",
        },
    )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_budget_carry_forward_override_and_validation(client):
    csrf = await register(client, "budget@example.com")

    empty = await client.get("/api/v1/budgets/2026-10")
    assert empty.status_code == 200
    assert empty.json()["limit_paise"] == 0
    assert empty.json()["is_inherited"] is False

    missing_csrf = await client.put(
        "/api/v1/budgets/2026-10",
        json={"limit_rupees": "300.00"},
    )
    assert missing_csrf.status_code == 403

    saved = await client.put(
        "/api/v1/budgets/2026-10",
        headers={"X-CSRF-Token": csrf},
        json={"limit_rupees": "300.00"},
    )
    assert saved.status_code == 200
    assert saved.json()["limit_paise"] == 30000
    assert saved.json()["limit_rupees"] == "300.00"
    assert saved.json()["is_inherited"] is False

    inherited = await client.get("/api/v1/budgets/2026-11")
    assert inherited.status_code == 200
    assert inherited.json()["limit_paise"] == 30000
    assert inherited.json()["is_inherited"] is True

    overridden = await client.put(
        "/api/v1/budgets/2026-11",
        headers={"X-CSRF-Token": csrf},
        json={"limit_rupees": "0.00"},
    )
    assert overridden.status_code == 200
    assert overridden.json()["limit_paise"] == 0
    assert overridden.json()["is_inherited"] is False

    invalid_month = await client.get("/api/v1/budgets/2026-13")
    assert invalid_month.status_code == 422
    invalid_year = await client.get("/api/v1/budgets/0000-01")
    assert invalid_year.status_code == 422
    invalid_precision = await client.put(
        "/api/v1/budgets/2026-12",
        headers={"X-CSRF-Token": csrf},
        json={"limit_rupees": "10.999"},
    )
    assert invalid_precision.status_code == 422


@pytest.mark.asyncio
async def test_dashboard_totals_boundaries_trend_and_empty_month(client):
    csrf = await register(client, "analytics@example.com")
    income_id = await create_category(client, csrf, "Salary", "INCOME")
    food_id = await create_category(client, csrf, "Food", "EXPENSE")
    travel_id = await create_category(client, csrf, "Travel", "EXPENSE")

    await create_transaction(client, csrf, income_id, "1000.00", "INCOME", "2026-11-01")
    await create_transaction(client, csrf, food_id, "200.00", "EXPENSE", "2026-11-30")
    await create_transaction(client, csrf, travel_id, "50.00", "EXPENSE", "2026-11-01")
    await create_transaction(client, csrf, food_id, "80.00", "EXPENSE", "2026-10-31")
    await create_transaction(client, csrf, food_id, "900.00", "EXPENSE", "2026-12-01")

    await client.put(
        "/api/v1/budgets/2026-10",
        headers={"X-CSRF-Token": csrf},
        json={"limit_rupees": "300.00"},
    )
    dashboard = await client.get("/api/v1/analytics/dashboard?month=2026-11")
    assert dashboard.status_code == 200
    body = dashboard.json()
    assert body["total_income_paise"] == 100000
    assert body["total_expense_paise"] == 25000
    assert body["net_savings_paise"] == 75000
    assert body["budget_limit_paise"] == 30000
    assert body["budget_remaining_paise"] == 5000
    assert body["budget_percentage_used"] == 83.33
    assert body["is_over_budget"] is False
    assert body["is_budget_inherited"] is True
    assert [row["total_spent_paise"] for row in body["category_breakdown"]] == [20000, 5000]
    assert [row["month"] for row in body["six_month_trend"]] == [
        "2026-06",
        "2026-07",
        "2026-08",
        "2026-09",
        "2026-10",
        "2026-11",
    ]
    assert [row["expense_paise"] for row in body["six_month_trend"]] == [
        0,
        0,
        0,
        0,
        8000,
        25000,
    ]

    empty_month = await client.get("/api/v1/analytics/dashboard?month=2026-08")
    assert empty_month.status_code == 200
    empty_body = empty_month.json()
    assert empty_body["total_income_paise"] == 0
    assert empty_body["total_expense_paise"] == 0
    assert empty_body["budget_limit_paise"] == 0
    assert empty_body["budget_percentage_used"] == 0
    assert empty_body["is_over_budget"] is False
    assert len(empty_body["six_month_trend"]) == 6


@pytest.mark.asyncio
async def test_dashboard_without_month_defaults_to_current_calendar_month(client):
    await register(client, "current-month@example.com")
    response = await client.get("/api/v1/analytics/dashboard")
    assert response.status_code == 200
    from datetime import date

    assert response.json()["month"] == date.today().strftime("%Y-%m")
