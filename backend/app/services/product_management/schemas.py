from typing import Literal
from pydantic import BaseModel, Field


class BusinessAnalysisOutput(BaseModel):
    business_problem: str = Field(..., min_length=1)
    problem_evidence: list[str] = Field(default_factory=list)
    affected_users: list[str] = Field(default_factory=list)
    current_workflow: str = ""
    user_pain_points: list[str] = Field(default_factory=list)
    desired_outcomes: list[str] = Field(default_factory=list)
    business_impact: str = ""
    constraints: list[str] = Field(default_factory=list)
    confirmed_facts: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    ready_for_prd: bool = False


class SolutionAlternative(BaseModel):
    solution_name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    expected_benefit: str = ""
    implementation_complexity: Literal["low", "medium", "high"] = "medium"
    dependencies: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    alignment_with_business_goal: str = ""


class SolutionChallengeOutput(BaseModel):
    proposed_solution: str = Field(..., min_length=1)
    assumptions_challenged: list[str] = Field(default_factory=list)
    disadvantages: list[str] = Field(default_factory=list)
    alternatives: list[SolutionAlternative] = Field(default_factory=list)
    trade_off_summary: str = ""
    recommendation: str = ""


class RequirementSpec(BaseModel):
    req_key: str = Field(..., min_length=2)
    description: str = Field(..., min_length=3)
    priority: Literal["low", "medium", "high", "critical"] = "medium"


class AcceptanceCriterion(BaseModel):
    req_key: str = Field(..., min_length=2)
    case_type: Literal["positive", "negative", "permission", "boundary"] = "positive"
    given: str = Field(..., min_length=1)
    when: str = Field(..., min_length=1)
    then: str = Field(..., min_length=1)
    is_ambiguous: bool = False


class AcceptanceCriteriaListOutput(BaseModel):
    criteria: list[AcceptanceCriterion] = Field(default_factory=list)


class SuccessMetric(BaseModel):
    metric_name: str = Field(..., min_length=1)
    metric_type: Literal["output", "outcome", "guardrail"] = "outcome"
    description: str = ""
    measurement_method: str = Field(..., min_length=1)
    baseline_value: str = "pending_input"
    target_value: str = "pending_input"
    measurement_period: str = "30 days"
    data_source: str = ""
    why_it_matters: str = ""
    assumptions: list[str] = Field(default_factory=list)


class SuccessMetricsListOutput(BaseModel):
    metrics: list[SuccessMetric] = Field(default_factory=list)


class DependencyItem(BaseModel):
    description: str = Field(..., min_length=1)
    dependency_type: str = "api"
    owner: str = "unassigned"
    status: str = "identified"
    impact_if_unresolved: str = ""
    related_req_key: str = ""


class EdgeCaseItem(BaseModel):
    scenario: str = Field(..., min_length=1)
    related_req_key: str = ""
    expected_handling: str = Field(..., min_length=1)


class DependenciesAndEdgeCasesOutput(BaseModel):
    dependencies: list[DependencyItem] = Field(default_factory=list)
    edge_cases: list[EdgeCaseItem] = Field(default_factory=list)


class GeneratedPRDOutput(BaseModel):
    title: str = Field(..., min_length=3)
    executive_summary: str = Field(..., min_length=1)
    business_problem: str = Field(..., min_length=1)
    problem_evidence: list[str] = Field(default_factory=list)
    background_context: str = ""
    goals: list[str] = Field(default_factory=list)
    non_goals: list[str] = Field(default_factory=list)
    target_users: list[str] = Field(default_factory=list)
    user_personas: list[str] = Field(default_factory=list)
    current_workflow: str = ""
    proposed_solution: str = ""
    alternatives_considered: list[SolutionAlternative] = Field(default_factory=list)
    functional_requirements: list[RequirementSpec] = Field(default_factory=list)
    non_functional_requirements: list[str] = Field(default_factory=list)
    dependencies: list[DependencyItem] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    edge_cases: list[EdgeCaseItem] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    acceptance_criteria: list[AcceptanceCriterion] = Field(default_factory=list)
    success_metrics: list[SuccessMetric] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    rollout_considerations: list[str] = Field(default_factory=list)
    engineering_notes: str = ""


class ConflictResolutionOption(BaseModel):
    option_title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    trade_offs: str = ""
    compliance_note: str = ""


class ConflictAnalysisOutput(BaseModel):
    conflict_detected: bool = True
    conflict_type: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    impact: str = Field(..., min_length=1)
    severity: Literal["low", "medium", "high", "critical"] = "high"
    resolution_options: list[ConflictResolutionOption] = Field(default_factory=list)
    recommended_decision_owner: str = "Product Manager & Compliance Reviewer"


class TicketSpec(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=5)
    ticket_type: Literal[
        "backend",
        "frontend",
        "database",
        "api",
        "testing",
        "infrastructure",
        "documentation",
    ] = "backend"
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    acceptance_criteria: list[str] = Field(default_factory=list)
    related_req_key: str = Field(..., min_length=2)
    dependencies: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)


class GeneratedTicketsOutput(BaseModel):
    tickets: list[TicketSpec] = Field(default_factory=list)
