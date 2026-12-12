import hashlib
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from sqlalchemy import select

from app.models.knowledge_ownership import AuditEvent
from app.models.password_reset import PasswordResetToken
from tests.conftest import make_user


def test_forgot_password_generic_response_for_existing_and_missing_email(
    client, db_session
):
    make_user(
        db_session,
        name="Reset User",
        email="resetuser@example.com",
        password="OldPassword1",
    )

    with patch("app.api.routes.auth.send_password_reset_email") as mock_send:
        r_missing = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "nobody@example.com"},
        )
        r_exists = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "resetuser@example.com"},
        )

    assert r_missing.status_code == 200
    assert r_exists.status_code == 200
    assert r_missing.json() == r_exists.json()
    assert "If an account exists with this email" in r_exists.json()["message"]
    mock_send.assert_called_once()


def test_reset_password_full_flow_single_use_and_audit(client, db_session):
    user, _ = make_user(
        db_session,
        name="Reset Flow",
        email="flow@example.com",
        password="OldPassword1",
    )

    captured_links: list[str] = []
    with patch(
        "app.api.routes.auth.send_password_reset_email",
        side_effect=lambda email, link: captured_links.append(link) or True,
    ):
        client.post("/api/v1/auth/forgot-password", json={"email": "flow@example.com"})
        first_token = captured_links[0].split("token=")[1]
        # Second request must invalidate first token
        client.post("/api/v1/auth/forgot-password", json={"email": "flow@example.com"})
        second_token = captured_links[1].split("token=")[1]

    # Raw token is NOT stored in DB; only SHA-256 hash is stored
    second_hash = hashlib.sha256(second_token.encode("utf-8")).hexdigest()
    db_tok = db_session.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == second_hash)
    )
    assert db_tok is not None
    assert db_tok.token_hash != second_token

    # Invalidated first token must fail
    fail_first = client.post(
        "/api/v1/auth/reset-password",
        json={"token": first_token, "new_password": "NewPassword1"},
    )
    assert fail_first.status_code == 400

    # Valid second token resets password
    ok_reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": second_token, "new_password": "NewPassword1"},
    )
    assert ok_reset.status_code == 200

    # Old password fails, new password succeeds
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "flow@example.com", "password": "OldPassword1"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "flow@example.com", "password": "NewPassword1"},
        ).status_code
        == 200
    )

    # Single-use: reusing second token fails
    reuse = client.post(
        "/api/v1/auth/reset-password",
        json={"token": second_token, "new_password": "AnotherPassword1"},
    )
    assert reuse.status_code == 400

    # Audit event recorded
    audit = db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.entity_id == str(user.id),
            AuditEvent.action == "password_reset_completed",
        )
    )
    assert audit is not None


def test_reset_password_rejects_expired_and_invalid_tokens(client, db_session):
    user, _ = make_user(
        db_session,
        name="Exp User",
        email="exp@example.com",
        password="OldPassword1",
    )
    raw = "expired_token_value_123456"
    db_session.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
        )
    )
    db_session.commit()

    assert (
        client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw, "new_password": "NewPassword1"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/v1/auth/reset-password",
            json={"token": "completely_invalid_token_123", "new_password": "NewPassword1"},
        ).status_code
        == 400
    )


def test_production_mode_never_exposes_dev_reset_link(client, db_session, monkeypatch):
    from app.core.config import settings

    make_user(
        db_session,
        name="Prod User",
        email="prodreset@example.com",
        password="OldPassword1",
    )
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "SMTP_HOST", "")

    res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "prodreset@example.com"},
    )
    assert res.status_code == 200
    assert res.json()["dev_reset_link"] is None


def test_password_reset_invalidates_existing_jwt_sessions(client, db_session):
    make_user(
        db_session,
        name="Session User",
        email="session_inv@example.com",
        password="OldPassword1",
    )

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "session_inv@example.com", "password": "OldPassword1"},
    )
    assert old_login.status_code == 200
    old_jwt = old_login.json()["access_token"]

    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {old_jwt}"},
        ).status_code
        == 200
    )

    captured = []
    with patch(
        "app.api.routes.auth.send_password_reset_email",
        side_effect=lambda email, link: captured.append(link) or True,
    ):
        client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "session_inv@example.com"},
        )
    raw_token = captured[0].split("token=")[1]

    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": "NewPassword1"},
    )
    assert reset_res.status_code == 200

    # Existing JWT issued before password reset must now be rejected (401)
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {old_jwt}"},
        ).status_code
        == 401
    )

    # New login issues a fresh JWT with incremented token_version -> 200 OK
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "session_inv@example.com", "password": "NewPassword1"},
    )
    assert new_login.status_code == 200
    new_jwt = new_login.json()["access_token"]
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {new_jwt}"},
        ).status_code
        == 200
    )


def test_smtp_failure_in_production_returns_generic_response_and_no_token(
    client, db_session, monkeypatch
):
    from app.core.config import settings

    make_user(
        db_session,
        name="SMTP Fail",
        email="smtpfail@example.com",
        password="OldPassword1",
    )
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.invalid.local")

    with patch("app.core.email.smtplib.SMTP", side_effect=ConnectionRefusedError("SMTP down")):
        res = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "smtpfail@example.com"},
        )
    assert res.status_code == 200
    assert (
        res.json()["message"]
        == "If an account exists with this email, you will receive password reset instructions."
    )
    assert res.json()["dev_reset_link"] is None
