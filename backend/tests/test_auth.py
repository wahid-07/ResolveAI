from datetime import timedelta
from app.core.security import create_access_token
from tests.conftest import make_user


def test_register_success(client):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Aarav Sharma",
            "email": "aarav@example.com",
            "password": "Password123",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["email"] == "aarav@example.com"
    assert data["role"] == "user"
    assert "password_hash" not in data
    assert "password" not in data


def test_register_duplicate_email(client):
    payload = {
        "name": "Aarav Sharma",
        "email": "dup@example.com",
        "password": "Password123",
    }
    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409


def test_login_success(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Login User",
            "email": "login@example.com",
            "password": "Password123",
        },
    )
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "Password123"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0
    assert data["access_token"]
    assert data["user"]["email"] == "login@example.com"


def test_login_incorrect_password(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "name": "Wrong Pass",
            "email": "wrongpass@example.com",
            "password": "Password123",
        },
    )
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "wrongpass@example.com", "password": "WrongPassword1"},
    )
    assert res.status_code == 401
    assert res.json()["detail"] == "Invalid email or password"


def test_me_missing_token(client):
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401


def test_me_invalid_token(client):
    res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert res.status_code == 401


def test_me_expired_token(client, db_session):
    user, _ = make_user(
        db_session,
        name="Expired User",
        email="expired@example.com",
    )
    expired_token, _ = create_access_token(
        subject=str(user.id),
        role=user.role,
        expires_delta=timedelta(seconds=-10),
    )
    res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert res.status_code == 401


def test_me_valid_token(client, db_session):
    user, token = make_user(
        db_session,
        name="Me User",
        email="me@example.com",
    )
    res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    assert res.json()["id"] == str(user.id)
    assert res.json()["email"] == "me@example.com"
