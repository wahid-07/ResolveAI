import json
from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.product_management.schemas import (
    AcceptanceCriteriaListOutput,
    BusinessAnalysisOutput,
    ConflictAnalysisOutput,
    DependenciesAndEdgeCasesOutput,
    GeneratedPRDOutput,
    GeneratedTicketsOutput,
    SolutionChallengeOutput,
    SuccessMetricsListOutput,
)

PM_SYSTEM_PROMPT = """You are a Senior AI Product Manager for ResolveAI.
STRICT RULES:
1. Never invent business facts, user counts, baseline metrics, target percentages, or timelines.
2. Clearly separate `confirmed_facts` from `assumptions` and `missing_information`.
3. If baseline or target metric values are not provided by stakeholders, set them to "pending_input".
4. Challenge proposed solutions constructively and explore practical alternatives with trade-offs.
5. For stakeholder conflicts, never pick a winner automatically; explain impact and propose options for human decision.
6. Return ONLY valid JSON matching the requested Pydantic schema."""


class ProductAgent:
    """Modular AI Product Manager powered by Gemini with strict Pydantic validation."""

    def __init__(self, gemini_client: GeminiClient | None = None):
        self.gemini_client = gemini_client or GeminiClient()

    async def analyze_business_problem(
        self,
        *,
        title: str,
        business_problem: str,
        context_notes: str = "",
        existing_facts: list[str] | None = None,
    ) -> GeminiCallResult:
        prompt = (
            f"Product Title: {title}\n"
            f"Business Problem / Request: {business_problem}\n"
            f"Additional Context: {context_notes or 'None'}\n"
            f"Already Confirmed Facts: {json.dumps(existing_facts or [])}\n\n"
            "Analyze the business problem, affected users, pain points, desired outcomes, "
            "assumptions vs confirmed facts, and missing information."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=PM_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=BusinessAnalysisOutput,
            temperature=0.2,
        )

    async def challenge_solution(
        self,
        *,
        business_problem: str,
        proposed_solution: str,
    ) -> GeminiCallResult:
        prompt = (
            f"Business Problem: {business_problem}\n"
            f"Proposed Solution: {proposed_solution}\n\n"
            "Challenge underlying assumptions, list disadvantages, and compare practical alternatives with trade-offs."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=PM_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=SolutionChallengeOutput,
            temperature=0.2,
        )

    async def generate_prd(
        self,
        *,
        title: str,
        business_problem: str,
        existing_document: dict | None = None,
        extra_context: str = "",
    ) -> GeminiCallResult:
        prompt = (
            f"Title: {title}\n"
            f"Business Problem: {business_problem}\n"
            f"Existing PRD State: {json.dumps(existing_document or {}, indent=2)[:4000]}\n"
            f"New Context / Feedback: {extra_context or 'None'}\n\n"
            "Generate a comprehensive, implementation-ready PRD. Preserve previously confirmed decisions, "
            "mark unknown metrics as 'pending_input', and list open questions clearly."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=PM_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=GeneratedPRDOutput,
            temperature=0.2,
        )

    async def generate_acceptance_criteria(
        self, *, functional_requirements: list[dict]
    ) -> GeminiCallResult:
        prompt = (
            f"Functional Requirements:\n{json.dumps(functional_requirements, indent=2)}\n\n"
            "Generate testable Given/When/Then acceptance criteria covering positive, negative, "
            "permission, and boundary cases linked to each req_key."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=PM_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=AcceptanceCriteriaListOutput,
            temperature=0.1,
        )

    async def generate_success_metrics(
        self, *, business_problem: str, goals: list[str]
    ) -> GeminiCallResult:
        prompt = (
            f"Business Problem: {business_problem}\n"
            f"Goals: {json.dumps(goals)}\n\n"
            "Propose measurable output, outcome, and guardrail metrics. Do NOT invent baseline or target values; "
            "use 'pending_input' when unknown."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=PM_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=SuccessMetricsListOutput,
            temperature=0.1,
        )

    async def analyze_dependencies_and_edge_cases(
        self, *, title: str, functional_requirements: list[dict]
    ) -> GeminiCallResult:
        prompt = (
            f"PRD Title: {title}\n"
            f"Functional Requirements:\n{json.dumps(functional_requirements, indent=2)}\n\n"
            "Identify concrete technical/operational dependencies and requirement-linked edge cases."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=PM_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=DependenciesAndEdgeCasesOutput,
            temperature=0.1,
        )

    async def analyze_conflict(
        self,
        *,
        requirement_a: str,
        stakeholder_a: str,
        requirement_b: str,
        stakeholder_b: str,
    ) -> GeminiCallResult:
        prompt = (
            f"Stakeholder A ({stakeholder_a}): {requirement_a}\n"
            f"Stakeholder B ({stakeholder_b}): {requirement_b}\n\n"
            "Analyze the contradiction, explain business and compliance/technical impact, "
            "and propose neutral resolution options without choosing a winner automatically."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=PM_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=ConflictAnalysisOutput,
            temperature=0.1,
        )

    async def generate_engineering_tickets(
        self, *, title: str, prd_version: int, requirements: list[dict]
    ) -> GeminiCallResult:
        prompt = (
            f"Approved PRD: {title} (v{prd_version})\n"
            f"Requirements:\n{json.dumps(requirements, indent=2)}\n\n"
            "Split these requirements into actionable, non-duplicate engineering tickets "
            "(backend, frontend, database, api, testing) linked by related_req_key. "
            "Do not invent assignees or effort estimates."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=PM_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=GeneratedTicketsOutput,
            temperature=0.1,
        )
