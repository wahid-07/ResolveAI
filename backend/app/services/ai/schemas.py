from enum import Enum
from pydantic import BaseModel, Field


class ClassificationCategory(str, Enum):
    BUG = "bug"
    FEATURE = "feature"
    ENHANCEMENT = "enhancement"
    CONFIGURATION_OPERATIONAL = "configuration_operational"
    DUPLICATE = "duplicate"


class WorkflowStage(str, Enum):
    GATHERING_REQUIREMENTS = "gathering_requirements"
    READY_FOR_CLASSIFICATION = "ready_for_classification"
    CLASSIFIED = "classified"
    NEEDS_CLARIFICATION = "needs_clarification"


class RequirementState(BaseModel):
    intent: str = ""
    problem_statement: str = ""
    business_context: str = ""
    affected_users: str = ""
    expected_behavior: str = ""
    actual_behavior: str = ""
    affected_module: str = ""
    business_impact: str = ""
    constraints: list[str] = Field(default_factory=list)
    known_facts: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    asked_questions: list[str] = Field(default_factory=list)
    answered_questions: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    completeness_score: int = Field(default=0, ge=0, le=100)
    ready_for_classification: bool = False


class RequirementAgentOutput(BaseModel):
    assistant_reply: str = Field(..., min_length=1)
    next_question: str | None = None
    requirement_state: RequirementState


class ClassificationAgentOutput(BaseModel):
    category: ClassificationCategory
    confidence: float = Field(..., ge=0.0, le=1.0)
    reasoning: str = Field(..., min_length=1)
    supporting_evidence: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    alternative_categories: list[ClassificationCategory] = Field(default_factory=list)
    requires_more_information: bool = False
    related_issue_ids: list[str] = Field(default_factory=list)
    next_action: str = Field(..., min_length=1)
    revision_reason: str | None = None
    assistant_reply: str = Field(..., min_length=1)
