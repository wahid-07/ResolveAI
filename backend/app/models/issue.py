import uuid
from sqlalchemy import String, Text, ForeignKey, DateTime, Float
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.session import Base


class Issue(Base):
    __tablename__ = "issues"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(
        String(50), default="unclassified"
    )
    priority: Mapped[str] = mapped_column(
        String(20), default="medium"
    )
    status: Mapped[str] = mapped_column(
        String(30), default="open"
    )
    confidence: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    classification_reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    expected_behavior: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    actual_behavior: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id")
    )
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("conversations.id"), nullable=True
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    @property
    def issue_type(self) -> str:
        return self.category
