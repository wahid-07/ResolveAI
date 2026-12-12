import uuid
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class KnowledgeSourceCreateRequest(BaseModel):
    source_type: Literal[
        "resolved_bug",
        "product_documentation",
        "historical_prd",
        "engineering_ticket",
        "investigation",
        "business_rule",
        "human_feedback",
        "resolution_summary",
    ]
    title: str = Field(..., min_length=3, max_length=255)
    description: str = ""
    source_ref: str | None = None
    content: str = Field(..., min_length=1)
    visibility: Literal["public", "restricted"] = "public"
    validity_status: Literal[
        "active", "outdated", "superseded", "under_review", "conflicting", "archived"
    ] = "active"


class KnowledgeSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_type: str
    title: str
    description: str
    source_ref: str | None = None
    version: int
    owner_id: uuid.UUID
    visibility: str
    validity_status: str
    approval_status: str
    ingestion_status: str
    ingestion_error: str | None = None
    created_at: datetime
    updated_at: datetime


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=2)
    top_k: int = Field(default=5, ge=1, le=20)
    min_similarity: float = Field(default=0.35, ge=0.0, le=1.0)
    source_types: list[str] | None = None
    include_outdated: bool = False


class KnowledgeFeedbackRequest(BaseModel):
    source_id: uuid.UUID | None = None
    execution_log_id: uuid.UUID | None = None
    feedback_type: str = Field(..., min_length=2, max_length=60)
    original_decision: str = Field(..., min_length=1)
    human_correction: str = Field(..., min_length=1)
    explanation: str = ""


class KnowledgeFeedbackReviewRequest(BaseModel):
    review_status: Literal["approved", "rejected"]


class KnowledgeFeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    source_id: uuid.UUID | None = None
    feedback_type: str
    original_decision: str
    human_correction: str
    explanation: str
    review_status: str
    created_at: datetime


class KnowledgeConflictCreateRequest(BaseModel):
    source_a_id: uuid.UUID
    source_b_id: uuid.UUID
    description: str = Field(..., min_length=5)


class KnowledgeConflictReviewRequest(BaseModel):
    winning_source_id: uuid.UUID
    resolution_notes: str = Field(..., min_length=3)


class KnowledgeConflictResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_a_id: uuid.UUID
    source_b_id: uuid.UUID
    description: str
    newer_source_id: uuid.UUID | None = None
    status: str
    resolution_notes: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class BlockerCreateRequest(BaseModel):
    blocker_type: str = Field(..., min_length=2, max_length=60)
    description: str = Field(..., min_length=3)
    impact: str = ""
    owner_id: uuid.UUID | None = None
    dependency_ref: str | None = None


class BlockerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    issue_id: uuid.UUID | None = None
    prd_id: uuid.UUID | None = None
    blocker_type: str
    description: str
    impact: str
    owner_id: uuid.UUID | None = None
    dependency_ref: str | None = None
    status: str
    created_at: datetime
    resolved_at: datetime | None = None


class FollowUpCreateRequest(BaseModel):
    issue_id: uuid.UUID | None = None
    prd_id: uuid.UUID | None = None
    recipient_id: uuid.UUID
    follow_up_type: str = Field(..., min_length=2, max_length=60)
    reason: str = Field(..., min_length=3)
    due_at: datetime | None = None


class FollowUpResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    issue_id: uuid.UUID | None = None
    prd_id: uuid.UUID | None = None
    recipient_id: uuid.UUID
    follow_up_type: str
    reason: str
    status: str
    attempt_count: int
    max_attempts: int
    due_at: datetime
    created_at: datetime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    notification_type: str
    content: str
    is_read: bool
    created_at: datetime


class OwnershipUpdateRequest(BaseModel):
    assigned_to: uuid.UUID | None = None
    status: str | None = None


class VerificationRequest(BaseModel):
    action: Literal["request", "submit"] = "request"
    resolution_summary: str = ""
    validation_evidence: str = ""
    outcome: Literal[
        "verified_resolved", "not_resolved", "partially_resolved"
    ] | None = None
    feedback: str = ""


class ReopenRequest(BaseModel):
    feedback: str = Field(..., min_length=3)


class VerificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    issue_id: uuid.UUID
    investigation_id: uuid.UUID | None = None
    resolution_summary: str
    validation_evidence: str
    requester_id: uuid.UUID
    outcome: str
    feedback: str | None = None
    created_at: datetime
    verified_at: datetime | None = None
