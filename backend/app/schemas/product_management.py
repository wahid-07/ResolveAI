import uuid
from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class PRDCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    business_problem: str = Field(..., min_length=5)
    conversation_id: uuid.UUID | None = None


class PRDUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    business_problem: str | None = Field(default=None, min_length=5)
    document: dict[str, Any] | None = None
    change_summary: str = Field(default="Updated PRD details", min_length=3)
    changed_sections: list[str] = Field(default_factory=list)


class ChallengeSolutionRequest(BaseModel):
    proposed_solution: str = Field(..., min_length=3)


class GeneratePRDRequest(BaseModel):
    extra_context: str = ""


class StakeholderAssignRequest(BaseModel):
    user_id: uuid.UUID
    stakeholder_role: str = Field(..., min_length=2, max_length=60)
    required_for_approval: bool = True


class StakeholderReviewRequest(BaseModel):
    approval_status: Literal["approved", "rejected", "changes_requested"]
    feedback: str = ""


class ConflictCreateRequest(BaseModel):
    requirement_a: str = Field(..., min_length=3)
    stakeholder_a: str = Field(..., min_length=2, max_length=120)
    requirement_b: str = Field(..., min_length=3)
    stakeholder_b: str = Field(..., min_length=2, max_length=120)
    decision_owner_id: uuid.UUID | None = None


class ConflictResolveRequest(BaseModel):
    selected_resolution: str = Field(..., min_length=3)
    rationale: str = Field(..., min_length=3)
    updated_requirement_text: str | None = None


class ProductRequirementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID | None = None
    title: str
    business_problem: str
    status: str
    current_version: int
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class PRDVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    prd_id: uuid.UUID
    version_number: int
    document: dict[str, Any]
    change_summary: str
    changed_sections: list[Any]
    created_by: uuid.UUID
    created_at: datetime


class PRDRequirementItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    prd_id: uuid.UUID
    version_number: int
    req_key: str
    req_type: str
    description: str
    priority: str
    status: str
    is_approved: bool
    created_at: datetime


class PRDStakeholderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    prd_id: uuid.UUID
    user_id: uuid.UUID
    stakeholder_role: str
    required_for_approval: bool
    approval_status: str
    feedback: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class PRDConflictResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    prd_id: uuid.UUID
    requirement_a: str
    requirement_b: str
    stakeholder_a: str
    stakeholder_b: str
    conflict_type: str
    description: str
    impact: str
    severity: str
    status: str
    resolution_options: list[Any]
    selected_resolution: str | None = None
    decision_owner_id: uuid.UUID | None = None
    resolved_by: uuid.UUID | None = None
    resolved_at: datetime | None = None
    created_at: datetime


class ProductDecisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    prd_id: uuid.UUID
    decision: str
    context: str
    alternatives_considered: list[Any]
    rationale: str
    decision_owner: str
    approval_status: str
    created_at: datetime


class TicketLinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    prd_id: uuid.UUID
    prd_version: int
    requirement_key: str
    issue_id: uuid.UUID
    ticket_type: str
    labels: list[Any]
    created_at: datetime


class PRDDetailResponse(BaseModel):
    prd: ProductRequirementResponse
    latest_version: PRDVersionResponse | None = None
    versions: list[PRDVersionResponse]
    requirements: list[PRDRequirementItemResponse]
    stakeholders: list[PRDStakeholderResponse]
    conflicts: list[PRDConflictResponse]
    decisions: list[ProductDecisionResponse]
    tickets: list[TicketLinkResponse]
