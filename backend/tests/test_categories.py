
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.category import Category, CategoryType


async def register(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Category Tester",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 200
    return client.cookies["csrf_token"]


@pytest.mark.asyncio
async def test_custom_category_crud_archive_and_system_defaults(client, db):
    csrf = await register(client, "categories@example.com")
    system_category = Category(
        name="Food",
        type=CategoryType.EXPENSE,
        user_id=None,
        color="#123456",
        icon="food",
        is_archived=False,
    )
    db.add(system_category)
    await db.commit()

    blank_name = await client.post(
        "/api/v1/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "   ", "type": "EXPENSE"},
    )
    assert blank_name.status_code == 422

    duplicate = await client.post(
        "/api/v1/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Food", "type": "EXPENSE"},
    )
    assert duplicate.status_code == 409

    created = await client.post(
        "/api/v1/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Travel", "type": "EXPENSE"},
    )
    assert created.status_code == 201
    category_id = created.json()["id"]
    assert created.json()["is_system"] is False
    duplicate_update = await client.patch(
        f"/api/v1/categories/{category_id}",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Food"},
    )
    assert duplicate_update.status_code == 409
    renamed = await client.patch(
        f"/api/v1/categories/{category_id}",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Holiday"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Holiday"

    listed = await client.get("/api/v1/categories")
    assert {item["name"] for item in listed.json()} == {"Food", "Holiday"}

    archived = await client.patch(
        f"/api/v1/categories/{category_id}/archive",
        headers={"X-CSRF-Token": csrf},
        json={"is_archived": True},
    )
    assert archived.status_code == 200
    assert archived.json()["is_archived"] is True
    assert [item["name"] for item in (await client.get("/api/v1/categories")).json()] == ["Food"]

    with_archived = await client.get("/api/v1/categories?include_archived=true")
    assert {item["name"] for item in with_archived.json()} == {"Food", "Holiday"}

    edit_system = await client.patch(
        f"/api/v1/categories/{system_category.id}",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Food Updated"},
    )
    assert edit_system.status_code == 404

    delete_archived = await client.delete(
        f"/api/v1/categories/{category_id}",
        headers={"X-CSRF-Token": csrf},
    )
    assert delete_archived.status_code == 204


@pytest.mark.asyncio
async def test_categories_are_isolated_between_users(client):
    csrf = await register(client, "owner@example.com")
    created = await client.post(
        "/api/v1/categories",
        headers={"X-CSRF-Token": csrf},
        json={"name": "Private", "type": "EXPENSE"},
    )
    category_id = created.json()["id"]

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as other_client:
        other_csrf = await register(other_client, "other@example.com")
        hidden = await other_client.patch(
            f"/api/v1/categories/{category_id}",
            headers={"X-CSRF-Token": other_csrf},
            json={"name": "Stolen"},
        )
        assert hidden.status_code == 404
        assert hidden.json()["detail"] == "Category not found"


@pytest.mark.asyncio
async def test_category_mutations_require_csrf(client):
    await register(client, "csrf-category@example.com")
    response = await client.post(
        "/api/v1/categories",
        json={"name": "No CSRF", "type": "EXPENSE"},
    )
    assert response.status_code == 403
