import json
from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.bug_resolution.schemas import RecoveryAnalysisOutput

MAX_RECOVERY_ATTEMPTS = 2

RECOVERY_SYSTEM_PROMPT = """You are the Failure Recovery Agent for ResolveAI.
A proposed fix failed automated tests in the isolated sandbox.

STRICT RULES:
1. Examine the actual test failure output and previous fix attempt.
2. Explain why the fix failed and list `revised_assumptions`.
3. If `attempt_number >= max_attempts`, set `should_retry = false`, `revised_fix = null`, and provide a clear `escalation_reason` + `recommended_engineer_action`.
4. Otherwise, propose a genuinely different `revised_fix` (never repeat the same failed patch).
5. Return ONLY valid JSON matching the required schema."""


class RecoveryManager:
    def __init__(self, gemini_client: GeminiClient | None = None):
        self.gemini_client = gemini_client or GeminiClient()

    async def analyze_failure(
        self,
        *,
        issue_title: str,
        root_cause: str,
        previous_fix: dict,
        test_output: str,
        attempt_number: int,
        max_attempts: int = MAX_RECOVERY_ATTEMPTS,
    ) -> GeminiCallResult:
        prompt = (
            f"Issue: {issue_title}\n"
            f"Current Root Cause Hypothesis: {root_cause}\n"
            f"Attempt Number: {attempt_number} of {max_attempts}\n\n"
            f"Previous Fix Proposal:\n{json.dumps(previous_fix, indent=2)}\n\n"
            f"Test Failure Output:\n{test_output[-3000:]}\n\n"
            "Analyze why the tests failed and decide whether to propose a revised fix or escalate."
        )
        return await self.gemini_client.generate_structured(
            system_instruction=RECOVERY_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=RecoveryAnalysisOutput,
            temperature=0.1,
        )

    def build_escalation_report(
        self,
        *,
        issue_title: str,
        issue_description: str,
        expected_behavior: str | None,
        actual_behavior: str | None,
        root_cause: str | None,
        evidence_summaries: list[str],
        fixes_attempted: list[dict],
        test_failures: list[str],
        escalation_reason: str,
        recommended_action: str,
    ) -> dict:
        return {
            "original_issue": issue_title,
            "description": issue_description,
            "expected_behavior": expected_behavior or "Not specified",
            "actual_behavior": actual_behavior or "Not specified",
            "suspected_root_cause": root_cause or "Unconfirmed",
            "investigation_performed": evidence_summaries,
            "fixes_attempted": fixes_attempted,
            "test_failures": test_failures,
            "escalation_reason": escalation_reason,
            "recommended_engineer_action": recommended_action,
        }
