import json
from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.bug_resolution.schemas import (
    RootCauseAnalysisOutput,
    ToolEvidenceItem,
)

RCA_SYSTEM_PROMPT = """You are the Root Cause Analysis Agent for ResolveAI.
Analyze the bug report and the actual tool evidence collected from the sandbox application.

STRICT RULES:
1. NEVER declare a root cause confirmed unless concrete tool evidence (logs, DB rows, API response, or source code lines) directly supports it.
2. Separate confirmed facts (`supporting_evidence`) from hypotheses (`potential_root_causes`).
3. Cite exact file paths and line numbers ONLY if they appear in the tool evidence.
4. If evidence is insufficient (e.g. vague symptom like "sometimes slow" with no error logs or failing metrics), set `confirmed_root_cause` to null, lower `confidence`, list `unresolved_questions`, and set `requires_human_review = true`.
5. Never claim a bug was reproduced unless a test or API evidence shows the mismatch.
6. Return ONLY valid JSON matching the required schema."""


class RootCauseAnalyzer:
    def __init__(self, gemini_client: GeminiClient):
        self.gemini_client = gemini_client

    async def analyze(
        self,
        *,
        issue_title: str,
        issue_description: str,
        expected_behavior: str | None,
        actual_behavior: str | None,
        evidence: list[ToolEvidenceItem],
    ) -> GeminiCallResult:
        prompt = (
            f"Issue Title: {issue_title}\n"
            f"Issue Description: {issue_description}\n"
            f"Expected Behavior: {expected_behavior or 'Not specified'}\n"
            f"Actual Behavior: {actual_behavior or 'Not specified'}\n\n"
            "Collected Sandbox Tool Evidence:\n"
            f"{json.dumps([e.model_dump() for e in evidence], indent=2)}\n\n"
            "Identify the root cause (or explain why evidence is insufficient) and recommend a safe fix."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=RCA_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=RootCauseAnalysisOutput,
            temperature=0.1,
        )
