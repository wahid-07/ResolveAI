import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New Conversation", min_length=1, max_length=255)


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    status: str
    created_at: datetime


class MessageCreateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=10000)


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    sender: str
    content: str
    created_at: datetime


class WorkflowStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    workflow_stage: str
    current_intent: str | None = None
    current_classification: str | None = None
    classification_confidence: float | None = None
    classification_reasoning: str | None = None
    next_action: str | None = None
    completeness_score: int
    requirement_state: dict[str, Any]
    updated_at: datetime


class ClassificationHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    previous_category: str | None = None
    new_category: str
    reason: str
    supporting_evidence: list[Any]
    confidence: float
    actor: str
    created_at: datetime


class ReclassifyRequest(BaseModel):
    reason_hint: str = Field(..., min_length=3, max_length=2000)


class MessageExchangeResponse(BaseModel):
    user_message: MessageResponse
    assistant_message: MessageResponse
    workflow_stage: str
    current_intent: str | None = None
    completeness_score: int
    follow_up_question: str | None = None
    classification: str | None = None
    classification_confidence: float | None = None
    classification_reasoning: str | None = None
    classification_revised: bool = False
    next_action: str | None = None
    requirement_state: dict[str, Any]
    related_issue_ids: list[str] = Field(default_factory=list)
