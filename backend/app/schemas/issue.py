import uuid
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

IssueType = Literal[
    "unclassified",
    "bug",
    "feature",
    "enhancement",
    "configuration",
    "duplicate",
]

IssueStatus = Literal[
    "open",
    "investigating",
    "waiting_for_information",
    "in_progress",
    "resolved",
    "closed",
    "escalated",
]

IssuePriority = Literal["low", "medium", "high", "critical"]


class IssueCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=5)
    issue_type: IssueType = "unclassified"
    priority: IssuePriority = "medium"
    classification_reason: str | None = None
    expected_behavior: str | None = None
    actual_behavior: str | None = None
    conversation_id: uuid.UUID | None = None


class IssueUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, min_length=5)
    issue_type: IssueType | None = None
    status: IssueStatus | None = None
    priority: IssuePriority | None = None
    classification_reason: str | None = None
    expected_behavior: str | None = None
    actual_behavior: str | None = None
    assigned_to: uuid.UUID | None = None


class IssueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    issue_type: str
    status: str
    priority: str
    confidence: float | None = None
    classification_reason: str | None = None
    expected_behavior: str | None = None
    actual_behavior: str | None = None
    created_by: uuid.UUID
    assigned_to: uuid.UUID | None = None
    conversation_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class IssueListResponse(BaseModel):
    items: list[IssueResponse]
    total: int
    skip: int
    limit: int
