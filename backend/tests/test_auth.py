import pytest


@pytest.mark.asyncio
async def test_register_login_me_logout_and_token_invalidation(client):
    register_response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "full_name": "Test User",
            "password": "StrongPassword123!",
        },
    )
    assert register_response.status_code == 200
    assert "access_token" in client.cookies
    assert "refresh_token" in client.cookies
    assert "csrf_token" in client.cookies
    old_refresh_token = client.cookies["refresh_token"]
    csrf = client.cookies["csrf_token"]

    me_response = await client.get("/api/v1/auth/me")
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "user@example.com"

    logout_response = await client.post(
        "/api/v1/auth/logout",
        headers={"X-CSRF-Token": csrf},
    )
    assert logout_response.status_code == 200
    assert "access_token" not in client.cookies

    me_after_logout = await client.get("/api/v1/auth/me")
    assert me_after_logout.status_code == 401

    old_refresh_response = await client.post(
        "/api/v1/auth/refresh",
        headers={
            "X-CSRF-Token": csrf,
            "Cookie": f"refresh_token={old_refresh_token}; csrf_token={csrf}",
        },
    )
    assert old_refresh_response.status_code == 401


@pytest.mark.asyncio
async def test_login_sets_cookies_and_refresh_requires_csrf(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "full_name": "Login User",
            "password": "StrongPassword123!",
        },
    )
    await client.post(
        "/api/v1/auth/logout",
        headers={"X-CSRF-Token": client.cookies["csrf_token"]},
    )

    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "StrongPassword123!"},
    )
    assert login_response.status_code == 200
    assert "access_token" in client.cookies

    missing_csrf = await client.post("/api/v1/auth/refresh")
    assert missing_csrf.status_code == 403

    valid_refresh = await client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": client.cookies["csrf_token"]},
    )
    assert valid_refresh.status_code == 200
    assert "access_token" in client.cookies


@pytest.mark.asyncio
async def test_login_does_not_reveal_registered_email(client):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "NotThePassword1"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"
