import uuid
from sqlalchemy import select

from app.models.knowledge_ownership import AuditEvent
from scripts.manage_role import update_role_cli
from tests.conftest import make_user


def test_public_registration_prevents_privilege_escalation(client):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Attacker",
            "email": "escalate@example.com",
            "password": "Password123",
            "role": "admin",
        },
    )
    assert res.status_code == 201
    assert res.json()["role"] == "user"


def test_role_change_permissions_validation_and_session_invalidation(
    client, db_session
):
    target_user, _ = make_user(
        db_session,
        name="Target User",
        email="role_target@example.com",
        password="Password123",
        role="user",
    )
    _, normal_token = make_user(
        db_session,
        name="Normal User",
        email="role_normal@example.com",
        role="user",
    )
    _, admin_token = make_user(
        db_session,
        name="Admin User",
        email="role_admin@example.com",
        role="admin",
    )

    # Target user logs in and receives pre-promotion JWT
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "role_target@example.com", "password": "Password123"},
    )
    assert old_login.status_code == 200
    old_jwt = old_login.json()["access_token"]

    # Normal user cannot change roles -> 403
    assert (
        client.patch(
            f"/api/v1/users/{target_user.id}/role",
            headers={"Authorization": f"Bearer {normal_token}"},
            json={"role": "developer"},
        ).status_code
        == 403
    )

    # Invalid role rejected -> 422
    assert (
        client.patch(
            f"/api/v1/users/{target_user.id}/role",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"role": "superadmin"},
        ).status_code
        == 422
    )

    # Nonexistent user -> 404
    assert (
        client.patch(
            f"/api/v1/users/{uuid.uuid4()}/role",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"role": "developer"},
        ).status_code
        == 404
    )

    # Admin promotes target user to developer -> token_version increments
    initial_tv = target_user.token_version
    promo = client.patch(
        f"/api/v1/users/{target_user.id}/role",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role": "developer"},
    )
    assert promo.status_code == 200
    assert promo.json()["role"] == "developer"
    db_session.refresh(target_user)
    assert target_user.token_version == initial_tv + 1

    # Unchanged role does NOT increment token_version
    same = client.patch(
        f"/api/v1/users/{target_user.id}/role",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role": "developer"},
    )
    assert same.status_code == 200
    db_session.refresh(target_user)
    assert target_user.token_version == initial_tv + 1

    # Old JWT is now invalid (401)
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {old_jwt}"},
        ).status_code
        == 401
    )

    # Newly issued JWT works with updated role
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "role_target@example.com", "password": "Password123"},
    )
    assert new_login.status_code == 200
    assert new_login.json()["user"]["role"] == "developer"
    new_jwt = new_login.json()["access_token"]
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {new_jwt}"},
        ).status_code
        == 200
    )

    # Audit event recorded
    audit = db_session.scalar(
        select(AuditEvent).where(
            AuditEvent.entity_id == str(target_user.id),
            AuditEvent.action == "user_role_updated",
        )
    )
    assert audit is not None
    assert audit.previous_state == "user"
    assert audit.new_state == "developer"


def test_local_cli_requires_confirmation_and_handles_missing_user(monkeypatch):
    # Invalid role
    assert update_role_cli("nobody@example.com", "superadmin") == 1
    # Missing user
    assert update_role_cli("nonexistent_cli_user@example.com", "admin") == 1
    # Confirmation aborted if user says no
    monkeypatch.setattr("builtins.input", lambda _: "no")
    assert update_role_cli("e2e_admin@example.com", "developer") == 1
