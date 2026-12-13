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


def test_production_security_validation_blocks_debug_and_weak_secret(monkeypatch):
    import pytest
    from app.core.config import Settings

    s_debug = Settings(
        DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/db",
        SECRET_KEY="a" * 40,
        APP_ENV="production",
        DEBUG=True,
    )
    with pytest.raises(RuntimeError, match="DEBUG must be false"):
        s_debug.validate_runtime_security()

    s_weak = Settings(
        DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/db",
        SECRET_KEY="short",
        APP_ENV="production",
        DEBUG=False,
    )
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        s_weak.validate_runtime_security()

    s_cors = Settings(
        DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/db",
        SECRET_KEY="b" * 40,
        CORS_ORIGINS="https://app.resolveai.io/, https://admin.resolveai.io",
    )
    assert s_cors.cors_origins_list == [
        "https://app.resolveai.io",
        "https://admin.resolveai.io",
    ]


def test_login_and_forgot_password_rate_limiting(client, monkeypatch):
    from app.core.config import settings
    from app.core.rate_limit import auth_rate_limiter

    auth_rate_limiter.clear()
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_MAX_REQUESTS", 2)
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_WINDOW_SECONDS", 60)
    try:
        for _ in range(2):
            r = client.post(
                "/api/v1/auth/login",
                json={"email": "rl@example.com", "password": "WrongPassword1"},
            )
            assert r.status_code == 401
        r_limited = client.post(
            "/api/v1/auth/login",
            json={"email": "rl@example.com", "password": "WrongPassword1"},
        )
        assert r_limited.status_code == 429
        assert "Retry-After" in r_limited.headers

        for _ in range(2):
            fp = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "unknown_rl@example.com"},
            )
            assert fp.status_code == 200
        fp_limited = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "unknown_rl@example.com"},
        )
        assert fp_limited.status_code == 429
    finally:
        auth_rate_limiter.clear()
