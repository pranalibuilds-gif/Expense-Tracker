import csv
import io
import re

import pytest
from httpx import AsyncClient


async def register(client: AsyncClient) -> str:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "export@example.com",
            "full_name": "Export Tester",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 200
    return client.cookies["csrf_token"]


@pytest.mark.asyncio
async def test_export_streams_all_filtered_rows_and_neutralizes_formulas(client):
    csrf = await register(client)
    category_response = await client.post(
        "/api/v1/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Food", "type": "EXPENSE"},
    )
    category_id = category_response.json()["id"]
    other_category_response = await client.post(
        "/api/v1/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Travel", "type": "EXPENSE"},
    )
    other_category_id = other_category_response.json()["id"]

    for index in range(22):
        response = await client.post(
            "/api/v1/transactions",
            headers={"X-CSRF-Token": csrf},
            json={
                "type": "EXPENSE",
                "amount_rupees": f"{index + 1}.00",
                "category_id": category_id,
                "transaction_date": "2026-11-15",
                "title": " =SUM(A1:A2)" if index == 0 else f"Meal {index}",
                "notes": "\t@cmd" if index == 1 else "lunch",
            },
        )
        assert response.status_code == 201

    excluded = await client.post(
        "/api/v1/transactions",
        headers={"X-CSRF-Token": csrf},
        json={
            "type": "EXPENSE",
            "amount_rupees": "100.00",
            "category_id": other_category_id,
            "transaction_date": "2026-11-15",
            "title": "Meal excluded by category",
        },
    )
    assert excluded.status_code == 201

    paginated = await client.get(
        "/api/v1/transactions",
        params={"category_id": category_id, "type": "EXPENSE", "page_size": 20},
    )
    assert paginated.json()["total"] == 22
    assert len(paginated.json()["items"]) == 20

    exported = await client.get(
        "/api/v1/transactions/export",
        params={
            "category_id": category_id,
            "type": "EXPENSE",
            "start_date": "2026-11-01",
            "end_date": "2026-11-30",
            "sort_by": "amount_paise",
            "sort_order": "asc",
        },
    )
    assert exported.status_code == 200
    assert exported.headers["content-type"].startswith("text/csv")
    disposition = exported.headers["content-disposition"]
    assert re.fullmatch(
        r'attachment; filename="transactions_\d{4}-\d{2}-\d{2}\.csv"',
        disposition,
    )
    rows = list(csv.DictReader(io.StringIO(exported.text)))
    assert len(rows) == 22
    assert rows[0]["amount_paise"] == "100"
    formula_title = next(row["title"] for row in rows if "SUM" in row["title"])
    assert formula_title == "'=SUM(A1:A2)"
    formula_note = next(row["notes"] for row in rows if "@cmd" in row["notes"])
    assert formula_note == "'\t@cmd"


@pytest.mark.asyncio
async def test_export_validates_date_range_and_requires_auth(client):
    unauthenticated = await client.get("/api/v1/transactions/export")
    assert unauthenticated.status_code == 401

    await register(client)
    invalid = await client.get(
        "/api/v1/transactions/export",
        params={"start_date": "2026-12-01", "end_date": "2026-11-01"},
    )
    assert invalid.status_code == 422
