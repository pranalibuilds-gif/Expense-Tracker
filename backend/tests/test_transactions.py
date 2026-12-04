import uuid
from datetime import date

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


async def register(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Transaction Tester",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 200
    return client.cookies["csrf_token"]


async def create_category(
    client: AsyncClient,
    csrf: str,
    name: str,
    category_type: str = "EXPENSE",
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
    *,
    title: str = "Lunch",
    transaction_date: str = "2026-11-05",
    transaction_type: str = "EXPENSE",
) -> dict:
    response = await client.post(
        "/api/v1/transactions",
        headers={"X-CSRF-Token": csrf},
        json={
            "type": transaction_type,
            "amount_rupees": amount,
            "category_id": category_id,
            "transaction_date": transaction_date,
            "title": title,
        },
    )
    return response


@pytest.mark.asyncio
async def test_transaction_paise_precision_and_amount_validation(client):
    csrf = await register(client, "money@example.com")
    category_id = await create_category(client, csrf, "Food")

    created = await create_transaction(client, csrf, category_id, "19.99")
    assert created.status_code == 201
    assert created.json()["amount_paise"] == 1999
    assert created.json()["amount_rupees"] == "19.99"

    trailing_zero = await create_transaction(client, csrf, category_id, "1.230")
    assert trailing_zero.status_code == 201
    assert trailing_zero.json()["amount_paise"] == 123

    for invalid_amount in ("0.00", "-50", "10.999"):
        invalid = await create_transaction(client, csrf, category_id, invalid_amount)
        assert invalid.status_code == 422
    too_large = await create_transaction(
        client,
        csrf,
        category_id,
        "92233720368547758.08",
    )
    assert too_large.status_code == 422


@pytest.mark.asyncio
async def test_transaction_category_type_and_archived_rules(client):
    csrf = await register(client, "category-rules@example.com")
    income_id = await create_category(client, csrf, "Salary", "INCOME")
    expense_id = await create_category(client, csrf, "Food")

    mismatch = await create_transaction(client, csrf, income_id, "100.00")
    assert mismatch.status_code == 422

    created = await create_transaction(client, csrf, expense_id, "20.00")
    transaction_id = created.json()["id"]
    archived = await client.patch(
        f"/api/v1/categories/{expense_id}/archive",
        headers={"X-CSRF-Token": csrf},
        json={"is_archived": True},
    )
    assert archived.status_code == 200

    new_using_archived = await create_transaction(client, csrf, expense_id, "5.00")
    assert new_using_archived.status_code == 409

    unchanged_archived_category = await client.patch(
        f"/api/v1/transactions/{transaction_id}",
        headers={"X-CSRF-Token": csrf},
        json={"title": "Updated after archive"},
    )
    assert unchanged_archived_category.status_code == 200
    assert unchanged_archived_category.json()["category_id"] == expense_id

    delete_category = await client.delete(
        f"/api/v1/categories/{expense_id}",
        headers={"X-CSRF-Token": csrf},
    )
    assert delete_category.status_code == 409


@pytest.mark.asyncio
async def test_transaction_pagination_filter_sort_and_crud(client):
    csrf = await register(client, "ledger@example.com")
    food_id = await create_category(client, csrf, "Food")
    transport_id = await create_category(client, csrf, "Transport")
    await create_transaction(client, csrf, food_id, "10.00", title="Cafe lunch")
    await create_transaction(
        client,
        csrf,
        transport_id,
        "25.50",
        title="Bus ticket",
        transaction_date="2026-11-10",
    )
    await create_transaction(
        client,
        csrf,
        food_id,
        "40.00",
        title="Dinner",
        transaction_date="2026-10-25",
    )

    filtered = await client.get(
        "/api/v1/transactions",
        params={
            "start_date": "2026-11-01",
            "end_date": "2026-11-30",
            "category_id": food_id,
            "type": "EXPENSE",
            "q": "cafe",
            "sort_by": "amount_paise",
            "sort_order": "asc",
            "page": 1,
            "page_size": 1,
        },
    )
    assert filtered.status_code == 200
    body = filtered.json()
    assert body["total"] == 1
    assert body["page"] == 1
    assert body["page_size"] == 1
    assert body["total_pages"] == 1
    assert body["items"][0]["title"] == "Cafe lunch"

    first_page = await client.get(
        "/api/v1/transactions",
        params={"page": 1, "page_size": 2, "sort_by": "transaction_date"},
    )
    assert first_page.status_code == 200
    assert first_page.json()["total"] == 3
    assert first_page.json()["total_pages"] == 2
    assert len(first_page.json()["items"]) == 2

    sorted_amounts = await client.get(
        "/api/v1/transactions",
        params={"sort_by": "amount_paise", "sort_order": "desc", "page_size": 3},
    )
    assert [
        item["amount_paise"] for item in sorted_amounts.json()["items"]
    ] == [4000, 2550, 1000]

    invalid_range = await client.get(
        "/api/v1/transactions",
        params={"start_date": "2026-12-01", "end_date": "2026-11-01"},
    )
    assert invalid_range.status_code == 422
    invalid_sort = await client.get("/api/v1/transactions?sort_by=title")
    assert invalid_sort.status_code == 422
    oversized_page = await client.get("/api/v1/transactions?page_size=101")
    assert oversized_page.status_code == 422

    transaction_id = body["items"][0]["id"]
    detail = await client.get(f"/api/v1/transactions/{transaction_id}")
    assert detail.status_code == 200
    update = await client.patch(
        f"/api/v1/transactions/{transaction_id}",
        headers={"X-CSRF-Token": csrf},
        json={"amount_rupees": "12.34", "title": "Cafe"},
    )
    assert update.status_code == 200
    assert update.json()["amount_paise"] == 1234

    deleted = await client.delete(
        f"/api/v1/transactions/{transaction_id}",
        headers={"X-CSRF-Token": csrf},
    )
    assert deleted.status_code == 204
    missing = await client.get(f"/api/v1/transactions/{transaction_id}")
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_transaction_and_category_ownership_are_hidden(client):
    csrf = await register(client, "transaction-owner@example.com")
    category_id = await create_category(client, csrf, "Private")
    transaction = await create_transaction(client, csrf, category_id, "15.00")
    transaction_id = transaction.json()["id"]

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as other_client:
        other_csrf = await register(other_client, "transaction-other@example.com")
        category = await create_category(other_client, other_csrf, "Other category")
        assert category
        get_other = await other_client.get(f"/api/v1/transactions/{transaction_id}")
        assert get_other.status_code == 404
        update_other = await other_client.patch(
            f"/api/v1/transactions/{transaction_id}",
            headers={"X-CSRF-Token": other_csrf},
            json={"title": "Unauthorized"},
        )
        assert update_other.status_code == 404
        delete_other = await other_client.delete(
            f"/api/v1/transactions/{transaction_id}",
            headers={"X-CSRF-Token": other_csrf},
        )
        assert delete_other.status_code == 404


@pytest.mark.asyncio
async def test_transaction_write_requires_csrf(client):
    await register(client, "csrf-transaction@example.com")
    response = await client.post(
        "/api/v1/transactions",
        json={
            "type": "EXPENSE",
            "amount_rupees": "1.00",
            "category_id": str(uuid.uuid4()),
            "transaction_date": date.today().isoformat(),
            "title": "Missing CSRF",
        },
    )
    assert response.status_code == 403
