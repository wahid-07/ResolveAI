import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.issue import Issue
from app.models.product_management import ProductRequirement
from app.models.knowledge_ownership import (
    FollowUp,
    IssueBlocker,
    Notification,
    ResolutionVerification,
)
from app.models.user import User
from app.schemas.knowledge_ownership import (
    BlockerCreateRequest,
    BlockerResponse,
    FollowUpCreateRequest,
    FollowUpResponse,
    NotificationResponse,
    OwnershipUpdateRequest,
    ReopenRequest,
    VerificationRequest,
    VerificationResponse,
)
from app.services.ownership.ownership_service import OwnershipService

router = APIRouter(prefix="/api/v1", tags=["Ownership & Follow-ups"])


def get_ownership_service() -> OwnershipService:
    return OwnershipService()


def _get_issue_with_access(db: Session, issue_id: uuid.UUID, user: User) -> Issue:
    issue = db.get(Issue, issue_id)
    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found"
        )
    role = (user.role or "").lower()
    if role == "admin":
        return issue
    if role == "developer" and (
        issue.assigned_to == user.id or issue.created_by == user.id
    ):
        return issue
    if issue.created_by == user.id:
        return issue
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to access this issue",
    )


@router.get("/issues/{issue_id}/ownership")
def get_issue_ownership(
    issue_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: OwnershipService = Depends(get_ownership_service),
):
    issue = _get_issue_with_access(db, issue_id, current_user)
    return svc.get_ownership_summary(db, issue)


@router.patch("/issues/{issue_id}/ownership")
def update_issue_ownership(
    issue_id: uuid.UUID,
    payload: OwnershipUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
    svc: OwnershipService = Depends(get_ownership_service),
):
    issue = _get_issue_with_access(db, issue_id, current_user)
    if payload.assigned_to is not None:
        assignee = db.get(User, payload.assigned_to)
        if assignee is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Assignee not found"
            )
        issue.assigned_to = payload.assigned_to
    if payload.status is not None:
        issue.status = payload.status
    db.commit()
    db.refresh(issue)
    return svc.get_ownership_summary(db, issue)


@router.get("/issues/{issue_id}/blockers", response_model=list[BlockerResponse])
def list_issue_blockers(
    issue_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_issue_with_access(db, issue_id, current_user)
    return list(
        db.scalars(
            select(IssueBlocker)
            .where(IssueBlocker.issue_id == issue_id)
            .order_by(IssueBlocker.created_at.desc())
        ).all()
    )


@router.post(
    "/issues/{issue_id}/blockers",
    response_model=BlockerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_blocker(
    issue_id: uuid.UUID,
    payload: BlockerCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: OwnershipService = Depends(get_ownership_service),
):
    _get_issue_with_access(db, issue_id, current_user)
    return svc.create_blocker(
        db,
        issue_id=issue_id,
        prd_id=None,
        blocker_type=payload.blocker_type,
        description=payload.description,
        impact=payload.impact,
        owner_id=payload.owner_id,
        dependency_ref=payload.dependency_ref,
        actor=f"user:{current_user.id}",
    )


@router.post("/blockers/{blocker_id}/resolve", response_model=BlockerResponse)
def resolve_blocker(
    blocker_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "developer")),
    svc: OwnershipService = Depends(get_ownership_service),
):
    blocker = db.get(IssueBlocker, blocker_id)
    if blocker is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Blocker not found"
        )
    return svc.resolve_blocker(db, blocker=blocker, actor=f"user:{current_user.id}")


@router.get("/follow-ups", response_model=list[FollowUpResponse])
def list_follow_ups(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role = (current_user.role or "").lower()
    stmt = select(FollowUp).order_by(FollowUp.due_at.asc())
    if role != "admin":
        stmt = stmt.where(FollowUp.recipient_id == current_user.id)
    return list(db.scalars(stmt).all())


@router.post(
    "/follow-ups",
    response_model=FollowUpResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_follow_up(
    payload: FollowUpCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: OwnershipService = Depends(get_ownership_service),
):
    role = (current_user.role or "").lower()
    if payload.issue_id is not None:
        _get_issue_with_access(db, payload.issue_id, current_user)
    if payload.prd_id is not None:
        prd = db.get(ProductRequirement, payload.prd_id)
        if prd is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="PRD not found"
            )
        if role != "admin" and prd.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to schedule follow-ups for this PRD",
            )
    if payload.recipient_id != current_user.id and role not in {"admin", "developer"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only developers or admins can schedule follow-ups for other users",
        )
    recipient = db.get(User, payload.recipient_id)
    if recipient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recipient user not found"
        )
    fu, _ = svc.schedule_follow_up(
        db,
        recipient_id=payload.recipient_id,
        follow_up_type=payload.follow_up_type,
        reason=payload.reason,
        issue_id=payload.issue_id,
        prd_id=payload.prd_id,
        due_at=payload.due_at,
        actor=f"user:{current_user.id}",
    )
    return fu


@router.post("/follow-ups/run-due", response_model=list[FollowUpResponse])
def run_due_follow_ups(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "developer")),
    svc: OwnershipService = Depends(get_ownership_service),
):
    return svc.execute_due_follow_ups(db)


@router.post("/follow-ups/{follow_up_id}/acknowledge", response_model=FollowUpResponse)
def acknowledge_follow_up(
    follow_up_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    fu = db.get(FollowUp, follow_up_id)
    if fu is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found"
        )
    if fu.recipient_id != current_user.id and (current_user.role or "").lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized"
        )
    fu.status = "acknowledged"
    db.commit()
    db.refresh(fu)
    return fu


@router.post("/follow-ups/{follow_up_id}/complete", response_model=FollowUpResponse)
def complete_follow_up(
    follow_up_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    fu = db.get(FollowUp, follow_up_id)
    if fu is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found"
        )
    if fu.recipient_id != current_user.id and (current_user.role or "").lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized"
        )
    fu.status = "completed"
    fu.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(fu)
    return fu


@router.get("/notifications", response_model=list[NotificationResponse])
def list_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == current_user.id)
            .order_by(Notification.created_at.desc())
        ).all()
    )


@router.post(
    "/notifications/{notification_id}/read",
    response_model=NotificationResponse,
)
def mark_notification_read(
    notification_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notif = db.get(Notification, notification_id)
    if notif is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found"
        )
    if notif.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized"
        )
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.post("/issues/{issue_id}/verification", response_model=VerificationResponse)
def handle_issue_verification(
    issue_id: uuid.UUID,
    payload: VerificationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: OwnershipService = Depends(get_ownership_service),
):
    issue = _get_issue_with_access(db, issue_id, current_user)
    role = (current_user.role or "").lower()

    if payload.action == "request":
        if role not in {"admin", "developer"}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only developer or admin can mark an issue resolved and request verification",
            )
        return svc.request_verification(
            db,
            issue=issue,
            resolution_summary=payload.resolution_summary or "Fix validated",
            validation_evidence=payload.validation_evidence,
            actor=f"user:{current_user.id}",
        )

    if issue.created_by != current_user.id and role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the original requester or admin can verify resolution",
        )
    if payload.outcome is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="outcome is required when submitting verification",
        )
    return svc.submit_verification(
        db,
        issue=issue,
        requester=current_user,
        outcome=payload.outcome,
        feedback=payload.feedback,
    )


@router.get("/issues/{issue_id}/verification", response_model=list[VerificationResponse])
def get_issue_verifications(
    issue_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_issue_with_access(db, issue_id, current_user)
    return list(
        db.scalars(
            select(ResolutionVerification)
            .where(ResolutionVerification.issue_id == issue_id)
            .order_by(ResolutionVerification.created_at.desc())
        ).all()
    )


@router.post("/issues/{issue_id}/reopen", response_model=VerificationResponse)
def reopen_issue(
    issue_id: uuid.UUID,
    payload: ReopenRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    svc: OwnershipService = Depends(get_ownership_service),
):
    issue = _get_issue_with_access(db, issue_id, current_user)
    role = (current_user.role or "").lower()
    if issue.created_by != current_user.id and role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the original requester or admin can reopen this issue",
        )
    return svc.submit_verification(
        db,
        issue=issue,
        requester=current_user,
        outcome="not_resolved",
        feedback=payload.feedback,
    )
