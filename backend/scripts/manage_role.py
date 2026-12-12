import argparse
import sys
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.knowledge_ownership import AuditEvent
from app.models.user import User

ALLOWED_ROLES = ("user", "developer", "admin")


def update_role_cli(email: str, target_role: str, *, auto_confirm: bool = False) -> int:
    normalized_email = email.strip().lower()
    normalized_role = target_role.strip().lower()
    if normalized_role not in ALLOWED_ROLES:
        print(f"Error: Unsupported role '{target_role}'. Allowed: {', '.join(ALLOWED_ROLES)}")
        return 1

    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == normalized_email))
        if user is None:
            print(f"Error: User not found for email '{normalized_email}'.")
            return 1

        if user.role == normalized_role:
            print(f"No change needed: user '{user.email}' already has role '{user.role}'.")
            return 0

        if not auto_confirm:
            reply = input(
                f"Confirm role change for '{user.email}' from '{user.role}' to '{normalized_role}'? [yes/no]: "
            ).strip().lower()
            if reply != "yes":
                print("Aborted: role change was not confirmed.")
                return 1

        prev_role = user.role
        user.role = normalized_role
        user.token_version = (user.token_version or 1) + 1
        db.add(
            AuditEvent(
                actor="local_cli",
                action="user_role_updated",
                entity_type="user",
                entity_id=str(user.id),
                previous_state=prev_role,
                new_state=normalized_role,
                reason="Updated via local role management CLI",
            )
        )
        db.commit()
        print(
            f"Success: updated '{user.email}' role '{prev_role}' -> '{normalized_role}' "
            f"(token_version={user.token_version})."
        )
        return 0
    except Exception as exc:
        db.rollback()
        print(f"Error: failed to update role: {exc}")
        return 1
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Safely assign or update a ResolveAI user's role locally."
    )
    parser.add_argument("--email", required=True, help="Registered user email address")
    parser.add_argument(
        "--role",
        required=True,
        choices=ALLOWED_ROLES,
        help="Target role (user, developer, admin)",
    )
    args = parser.parse_args()
    return update_role_cli(args.email, args.role)


if __name__ == "__main__":
    sys.exit(main())
