import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import require_roles
from app.db.session import get_db
from app.models.knowledge_ownership import AuditEvent
from app.models.user import User
from app.schemas.auth import RoleUpdateRequest, UserResponse

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


@router.get("", response_model=list[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    return list(users)


@router.patch("/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: uuid.UUID,
    payload: RoleUpdateRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_roles("admin")),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if user.role != payload.role:
        prev_role = user.role
        user.role = payload.role
        user.token_version = (user.token_version or 1) + 1
        db.add(
            AuditEvent(
                actor=f"user:{admin_user.id}",
                action="user_role_updated",
                entity_type="user",
                entity_id=str(user.id),
                previous_state=prev_role,
                new_state=payload.role,
                reason="Admin role update",
            )
        )
        db.commit()
        db.refresh(user)

    return user
