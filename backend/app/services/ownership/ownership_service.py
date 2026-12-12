import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.bug_resolution import BugInvestigation
from app.models.issue import Issue
from app.models.knowledge_ownership import (
    AuditEvent,
    FollowUp,
    IssueBlocker,
    Notification,
    ResolutionVerification,
)
from app.models.user import User


class OwnershipService:
    """Manages issue ownership, blockers, persistent follow-ups, notifications, and resolution verification."""

    def get_ownership_summary(self, db: Session, issue: Issue) -> dict:
        blockers = list(
            db.scalars(
                select(IssueBlocker)
                .where(IssueBlocker.issue_id == issue.id)
                .order_by(IssueBlocker.created_at.desc())
            ).all()
        )
        open_blockers = [b for b in blockers if b.status == "open"]

        follow_ups = list(
            db.scalars(
                select(FollowUp)
                .where(FollowUp.issue_id == issue.id)
                .order_by(FollowUp.created_at.desc())
            ).all()
        )
        verifications = list(
            db.scalars(
                select(ResolutionVerification)
                .where(ResolutionVerification.issue_id == issue.id)
                .order_by(ResolutionVerification.created_at.desc())
            ).all()
        )
        assignee = db.get(User, issue.assigned_to) if issue.assigned_to else None
        requester = db.get(User, issue.created_by)

        if open_blockers:
            next_step = f"Resolve {len(open_blockers)} open blocker(s): {open_blockers[0].description}"
        elif issue.assigned_to is None:
            next_step = "Assign an engineering owner to this issue."
        elif issue.status == "resolved":
            next_step = "Awaiting requester verification to confirm resolution."
        elif issue.status == "reopened":
            next_step = "Re-investigate reopened issue using prior resolution context."
        else:
            next_step = f"Continue work under current status '{issue.status}'."

        return {
            "issue_id": str(issue.id),
            "status": issue.status,
            "requester_name": requester.name if requester else "Unknown",
            "assigned_to": str(issue.assigned_to) if issue.assigned_to else None,
            "assigned_to_name": assignee.name if assignee else "Unassigned",
            "open_blockers_count": len(open_blockers),
            "pending_follow_ups_count": sum(
                1 for f in follow_ups if f.status in {"scheduled", "pending", "sent"}
            ),
            "latest_verification_outcome": verifications[0].outcome if verifications else None,
            "next_action": next_step,
            "last_updated": issue.updated_at.isoformat() if issue.updated_at else "",
        }

    def create_blocker(
        self,
        db: Session,
        *,
        issue_id: uuid.UUID | None,
        prd_id: uuid.UUID | None,
        blocker_type: str,
        description: str,
        impact: str,
        owner_id: uuid.UUID | None,
        dependency_ref: str | None,
        actor: str,
    ) -> IssueBlocker:
        blocker = IssueBlocker(
            issue_id=issue_id,
            prd_id=prd_id,
            blocker_type=blocker_type,
            description=description,
            impact=impact,
            owner_id=owner_id,
            dependency_ref=dependency_ref,
            status="open",
        )
        db.add(blocker)
        db.flush()
        db.add(
            AuditEvent(
                actor=actor,
                action="blocker_created",
                entity_type="issue" if issue_id else "prd",
                entity_id=str(issue_id or prd_id),
                new_state=description,
                reason=blocker_type,
            )
        )
        if owner_id:
            db.add(
                Notification(
                    user_id=owner_id,
                    entity_type="issue" if issue_id else "prd",
                    entity_id=issue_id or prd_id,
                    notification_type="blocker_assigned",
                    content=f"Blocker detected: {description}",
                )
            )
        db.commit()
        db.refresh(blocker)
        return blocker

    def resolve_blocker(
        self, db: Session, *, blocker: IssueBlocker, actor: str
    ) -> IssueBlocker:
        blocker.status = "resolved"
        blocker.resolved_at = datetime.now(timezone.utc)
        db.add(
            AuditEvent(
                actor=actor,
                action="blocker_resolved",
                entity_type="blocker",
                entity_id=str(blocker.id),
                previous_state="open",
                new_state="resolved",
            )
        )
        db.commit()
        db.refresh(blocker)
        return blocker

    def schedule_follow_up(
        self,
        db: Session,
        *,
        recipient_id: uuid.UUID,
        follow_up_type: str,
        reason: str,
        issue_id: uuid.UUID | None = None,
        prd_id: uuid.UUID | None = None,
        due_at: datetime | None = None,
        max_attempts: int = 3,
        actor: str = "system",
    ) -> tuple[FollowUp, bool]:
        existing = db.scalar(
            select(FollowUp).where(
                FollowUp.issue_id == issue_id,
                FollowUp.prd_id == prd_id,
                FollowUp.recipient_id == recipient_id,
                FollowUp.follow_up_type == follow_up_type,
                FollowUp.status.in_(["scheduled", "pending", "sent"]),
            )
        )
        if existing is not None:
            return existing, True

        due = due_at or datetime.now(timezone.utc)
        fu = FollowUp(
            issue_id=issue_id,
            prd_id=prd_id,
            recipient_id=recipient_id,
            follow_up_type=follow_up_type,
            reason=reason,
            status="pending",
            attempt_count=0,
            max_attempts=max_attempts,
            due_at=due,
            next_scheduled_at=due,
        )
        db.add(fu)
        db.flush()
        db.add(
            AuditEvent(
                actor=actor,
                action="follow_up_scheduled",
                entity_type="follow_up",
                entity_id=str(fu.id),
                new_state=follow_up_type,
                reason=reason,
            )
        )
        db.commit()
        db.refresh(fu)
        return fu, False

    def execute_due_follow_ups(self, db: Session) -> list[FollowUp]:
        now = datetime.now(timezone.utc)
        due_items = list(
            db.scalars(
                select(FollowUp).where(
                    FollowUp.status.in_(["scheduled", "pending"]),
                    FollowUp.due_at <= now,
                )
            ).all()
        )
        executed: list[FollowUp] = []
        for fu in due_items:
            if fu.attempt_count >= fu.max_attempts:
                fu.status = "cancelled"
                continue

            fu.attempt_count += 1
            fu.last_attempted_at = now
            fu.status = "sent"
            fu.next_scheduled_at = (
                now + timedelta(hours=24) if fu.attempt_count < fu.max_attempts else None
            )

            entity_type = "issue" if fu.issue_id else "prd"
            entity_id = fu.issue_id or fu.prd_id or fu.id
            db.add(
                Notification(
                    user_id=fu.recipient_id,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    notification_type="follow_up_reminder",
                    content=f"Follow-up ({fu.follow_up_type}): {fu.reason}",
                )
            )
            db.add(
                AuditEvent(
                    actor="follow_up_worker",
                    action="follow_up_executed",
                    entity_type="follow_up",
                    entity_id=str(fu.id),
                    new_state=f"sent (attempt {fu.attempt_count})",
                    reason=fu.reason,
                )
            )
            executed.append(fu)

        db.commit()
        return executed

    def request_verification(
        self,
        db: Session,
        *,
        issue: Issue,
        resolution_summary: str,
        validation_evidence: str,
        actor: str,
    ) -> ResolutionVerification:
        latest_inv = db.scalar(
            select(BugInvestigation)
            .where(BugInvestigation.issue_id == issue.id)
            .order_by(BugInvestigation.created_at.desc())
        )
        prev_status = issue.status
        issue.status = "resolved"

        ver = ResolutionVerification(
            issue_id=issue.id,
            investigation_id=latest_inv.id if latest_inv else None,
            resolution_summary=resolution_summary,
            validation_evidence=validation_evidence,
            requester_id=issue.created_by,
            outcome="awaiting_requester",
        )
        db.add(ver)
        db.flush()
        db.add(
            Notification(
                user_id=issue.created_by,
                entity_type="issue",
                entity_id=issue.id,
                notification_type="verification_requested",
                content=f"Issue '{issue.title}' was marked resolved. Please verify if the problem is fixed.",
            )
        )
        db.add(
            AuditEvent(
                actor=actor,
                action="resolution_verification_requested",
                entity_type="issue",
                entity_id=str(issue.id),
                previous_state=prev_status,
                new_state="resolved",
                reason=resolution_summary,
            )
        )
        db.commit()
        db.refresh(ver)
        return ver

    def submit_verification(
        self,
        db: Session,
        *,
        issue: Issue,
        requester: User,
        outcome: str,
        feedback: str = "",
    ) -> ResolutionVerification:
        ver = db.scalar(
            select(ResolutionVerification)
            .where(ResolutionVerification.issue_id == issue.id)
            .order_by(ResolutionVerification.created_at.desc())
        )
        if ver is None:
            ver = ResolutionVerification(
                issue_id=issue.id,
                resolution_summary="Manual resolution check",
                requester_id=issue.created_by,
                outcome=outcome,
                feedback=feedback,
            )
            db.add(ver)
        else:
            ver.outcome = outcome
            ver.feedback = feedback
            ver.verified_at = datetime.now(timezone.utc)

        prev_status = issue.status
        if outcome == "verified_resolved":
            issue.status = "closed"
        else:
            issue.status = "reopened"
            notify_target = issue.assigned_to or issue.created_by
            db.add(
                Notification(
                    user_id=notify_target,
                    entity_type="issue",
                    entity_id=issue.id,
                    notification_type="issue_reopened",
                    content=f"Issue '{issue.title}' was reopened by requester: {feedback or outcome}",
                )
            )

        db.add(
            AuditEvent(
                actor=f"user:{requester.id}",
                action="resolution_verified" if outcome == "verified_resolved" else "issue_reopened",
                entity_type="issue",
                entity_id=str(issue.id),
                previous_state=prev_status,
                new_state=issue.status,
                reason=feedback or outcome,
            )
        )
        db.commit()
        db.refresh(ver)
        return ver
