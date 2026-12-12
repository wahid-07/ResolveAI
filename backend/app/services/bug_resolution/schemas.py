from pydantic import BaseModel, Field


class ToolEvidenceItem(BaseModel):
    tool_name: str
    evidence_type: str
    summary: str
    content: str
    file_path: str | None = None
    status: str = "success"


class RootCauseAnalysisOutput(BaseModel):
    summary: str = Field(..., min_length=1)
    confirmed_root_cause: str | None = None
    potential_root_causes: list[str] = Field(default_factory=list)
    supporting_evidence: list[str] = Field(default_factory=list)
    contradicting_evidence: list[str] = Field(default_factory=list)
    affected_components: list[str] = Field(default_factory=list)
    affected_files: list[str] = Field(default_factory=list)
    reproduction_steps: list[str] = Field(default_factory=list)
    impact: str = ""
    confidence: float = Field(..., ge=0.0, le=1.0)
    unresolved_questions: list[str] = Field(default_factory=list)
    recommended_fix: str = ""
    requires_human_review: bool = True


class FixProposalOutput(BaseModel):
    root_cause_summary: str = Field(..., min_length=1)
    target_file: str = Field(..., min_length=1)
    search_snippet: str = Field(..., min_length=1)
    replacement_snippet: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    expected_result: str = Field(..., min_length=1)
    risks: list[str] = Field(default_factory=list)
    test_plan: str = Field(..., min_length=1)
    rollback_plan: str = Field(..., min_length=1)


class RecoveryAnalysisOutput(BaseModel):
    failure_reason: str = Field(..., min_length=1)
    revised_assumptions: list[str] = Field(default_factory=list)
    should_retry: bool
    escalation_reason: str | None = None
    revised_fix: FixProposalOutput | None = None
    recommended_engineer_action: str = Field(..., min_length=1)
