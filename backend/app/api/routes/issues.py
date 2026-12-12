import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.conversation import Conversation
from app.models.issue import Issue
from app.models.user import User
from app.schemas.issue import (
    IssueCreateRequest,
    IssueListResponse,
    IssuePriority,
    IssueResponse,
    IssueStatus,
    IssueType,
    IssueUpdateRequest,
)

router = APIRouter(prefix="/api/v1/issues", tags=["Issues"])


def _can_access_issue(user: User, issue: Issue) -> bool:
    role = (user.role or "").lower()
    if role == "admin":
        return True
    if role == "developer":
        return issue.assigned_to == user.id or issue.created_by == user.id
    return issue.created_by == user.id


@router.post(
    "",
    response_model=IssueResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue(
    payload: IssueCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.conversation_id is not None:
        conv = db.get(Conversation, payload.conversation_id)
        if conv is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced conversation not found",
            )
        if conv.user_id != current_user.id and (current_user.role or "").lower() != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot link an issue to another user's conversation",
            )

    issue = Issue(
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.issue_type,
        priority=payload.priority,
        status="open",
        classification_reason=payload.classification_reason,
        expected_behavior=payload.expected_behavior,
        actual_behavior=payload.actual_behavior,
        created_by=current_user.id,
        conversation_id=payload.conversation_id,
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return issue


@router.get("", response_model=IssueListResponse)
def list_issues(
    status_filter: IssueStatus | None = Query(default=None, alias="status"),
    issue_type: IssueType | None = Query(default=None),
    priority: IssuePriority | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Issue)
    count_stmt = select(func.count(Issue.id))

    role = (current_user.role or "").lower()
    if role == "developer":
        access_filter = or_(
            Issue.assigned_to == current_user.id,
            Issue.created_by == current_user.id,
        )
        stmt = stmt.where(access_filter)
        count_stmt = count_stmt.where(access_filter)
    elif role != "admin":
        access_filter = Issue.created_by == current_user.id
        stmt = stmt.where(access_filter)
        count_stmt = count_stmt.where(access_filter)

    if status_filter is not None:
        stmt = stmt.where(Issue.status == status_filter)
        count_stmt = count_stmt.where(Issue.status == status_filter)
    if issue_type is not None:
        stmt = stmt.where(Issue.category == issue_type)
        count_stmt = count_stmt.where(Issue.category == issue_type)
    if priority is not None:
        stmt = stmt.where(Issue.priority == priority)
        count_stmt = count_stmt.where(Issue.priority == priority)

    total = db.scalar(count_stmt) or 0
    items = db.scalars(
        stmt.order_by(Issue.created_at.desc()).offset(skip).limit(limit)
    ).all()

    return IssueListResponse(
        items=[IssueResponse.model_validate(item) for item in items],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{issue_id}", response_model=IssueResponse)
def get_issue(
    issue_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    issue = db.get(Issue, issue_id)
    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found",
        )
    if not _can_access_issue(current_user, issue):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this issue",
        )
    return issue


@router.patch("/{issue_id}", response_model=IssueResponse)
def update_issue(
    issue_id: uuid.UUID,
    payload: IssueUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    issue = db.get(Issue, issue_id)
    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found",
        )
    if not _can_access_issue(current_user, issue):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this issue",
        )

    role = (current_user.role or "").lower()
    updates = payload.model_dump(exclude_unset=True)

    if "assigned_to" in updates and role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can assign issues",
        )
    if "status" in updates and role not in {"admin", "developer"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only developers or admins can update issue status",
        )
    if "assigned_to" in updates and updates["assigned_to"] is not None:
        assignee = db.get(User, updates["assigned_to"])
        if assignee is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assigned user not found",
            )

    for field, value in updates.items():
        if field == "issue_type":
            issue.category = value
        else:
            setattr(issue, field, value)

    db.commit()
    db.refresh(issue)
    return issue


@router.delete("/{issue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_issue(
    issue_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    issue = db.get(Issue, issue_id)
    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found",
        )
    db.delete(issue)
    db.commit()
    return None
