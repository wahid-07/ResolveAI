import uuid
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.session import Base


class ProductRequirement(Base):
    __tablename__ = "product_requirements"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255))
    business_problem: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(40), default="draft")
    current_version: Mapped[int] = mapped_column(Integer, default=1)
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class PRDVersion(Base):
    __tablename__ = "prd_versions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    prd_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_requirements.id", ondelete="CASCADE"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer)
    document: Mapped[dict] = mapped_column(JSON, default=dict)
    change_summary: Mapped[str] = mapped_column(Text, default="Initial PRD version")
    changed_sections: Mapped[list] = mapped_column(JSON, default=list)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PRDRequirementItem(Base):
    __tablename__ = "prd_requirement_items"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    prd_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_requirements.id", ondelete="CASCADE"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    req_key: Mapped[str] = mapped_column(String(30))
    req_type: Mapped[str] = mapped_column(String(30), default="functional")
    description: Mapped[str] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    status: Mapped[str] = mapped_column(String(30), default="proposed")
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PRDStakeholder(Base):
    __tablename__ = "prd_stakeholders"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    prd_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_requirements.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    stakeholder_role: Mapped[str] = mapped_column(String(60))
    required_for_approval: Mapped[bool] = mapped_column(Boolean, default=True)
    approval_status: Mapped[str] = mapped_column(String(30), default="pending")
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[DateTime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PRDConflict(Base):
    __tablename__ = "prd_conflicts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    prd_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_requirements.id", ondelete="CASCADE"), index=True
    )
    requirement_a: Mapped[str] = mapped_column(Text)
    requirement_b: Mapped[str] = mapped_column(Text)
    stakeholder_a: Mapped[str] = mapped_column(String(120))
    stakeholder_b: Mapped[str] = mapped_column(String(120))
    conflict_type: Mapped[str] = mapped_column(String(60))
    description: Mapped[str] = mapped_column(Text)
    impact: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(20), default="high")
    status: Mapped[str] = mapped_column(String(30), default="detected")
    resolution_options: Mapped[list] = mapped_column(JSON, default=list)
    selected_resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    decision_owner_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolved_at: Mapped[DateTime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class ProductDecision(Base):
    __tablename__ = "product_decisions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    prd_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_requirements.id", ondelete="CASCADE"), index=True
    )
    decision: Mapped[str] = mapped_column(Text)
    context: Mapped[str] = mapped_column(Text)
    alternatives_considered: Mapped[list] = mapped_column(JSON, default=list)
    rationale: Mapped[str] = mapped_column(Text)
    decision_owner: Mapped[str] = mapped_column(String(120))
    approval_status: Mapped[str] = mapped_column(String(30), default="recorded")
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class EngineeringTicketLink(Base):
    __tablename__ = "engineering_ticket_links"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    prd_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_requirements.id", ondelete="CASCADE"), index=True
    )
    prd_version: Mapped[int] = mapped_column(Integer, default=1)
    requirement_key: Mapped[str] = mapped_column(String(30))
    issue_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("issues.id", ondelete="CASCADE"), index=True
    )
    ticket_type: Mapped[str] = mapped_column(String(40), default="backend")
    labels: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
