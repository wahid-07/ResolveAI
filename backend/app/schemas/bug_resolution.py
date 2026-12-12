import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class InvestigationEvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    investigation_id: uuid.UUID
    tool_name: str
    evidence_type: str
    summary: str
    content: str
    file_path: str | None = None
    execution_status: str
    created_at: datetime


class FixProposalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    investigation_id: uuid.UUID
    attempt_number: int
    target_file: str
    search_snippet: str
    replacement_snippet: str
    explanation: str
    expected_result: str
    risks: list[Any]
    test_plan: str
    rollback_plan: str
    diff_preview: str | None = None
    approval_status: str
    approved_by: uuid.UUID | None = None
    approved_at: datetime | None = None
    applied: bool
    created_at: datetime


class TestExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    investigation_id: uuid.UUID
    fix_proposal_id: uuid.UUID | None = None
    attempt_number: int
    command_id: str
    exit_code: int
    passed: bool
    output: str
    duration_ms: int
    created_at: datetime


class BugInvestigationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    issue_id: uuid.UUID
    conversation_id: uuid.UUID | None = None
    status: str
    current_stage: str
    summary: str | None = None
    root_cause: str | None = None
    is_root_cause_confirmed: bool
    confidence: float | None = None
    rca_details: dict[str, Any]
    escalation_report: dict[str, Any] | None = None
    pr_details: dict[str, Any] | None = None
    retry_count: int
    created_at: datetime
    updated_at: datetime


class InvestigationDetailResponse(BaseModel):
    investigation: BugInvestigationResponse
    evidence: list[InvestigationEvidenceResponse]
    fix_proposals: list[FixProposalResponse]
    test_executions: list[TestExecutionResponse]


class ProposeFixRequest(BaseModel):
    target_file: str = Field(
        default="app/services/metrics_service.py", min_length=3, max_length=255
    )


class ApproveFixRequest(BaseModel):
    fix_proposal_id: uuid.UUID
    decision: str = Field(default="approved", pattern="^(approved|rejected)$")


class RunTestsRequest(BaseModel):
    fix_proposal_id: uuid.UUID | None = None


class EscalateRequest(BaseModel):
    reason: str = Field(
        default="Autonomous resolution could not validate a passing fix.",
        min_length=3,
        max_length=1000,
    )
    recommended_action: str = Field(
        default="Engineer should review evidence and failed test output.",
        min_length=3,
        max_length=1000,
    )
