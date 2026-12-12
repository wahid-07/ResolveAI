from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.ai.prompt_manager import (
    REQUIREMENT_SYSTEM_PROMPT,
    build_requirement_prompt,
)
from app.services.ai.schemas import RequirementAgentOutput, RequirementState


class RequirementAgent:
    """Extracts facts, tracks missing info, and generates contextual follow-up questions."""

    def __init__(self, gemini_client: GeminiClient):
        self.gemini_client = gemini_client

    async def analyze(
        self,
        *,
        latest_message: str,
        history: list[dict[str, str]],
        current_state: RequirementState,
        current_classification: str | None = None,
    ) -> GeminiCallResult:
        prompt = build_requirement_prompt(
            latest_message=latest_message,
            history=history,
            current_state=current_state,
            current_classification=current_classification,
        )
        return await self.gemini_client.generate_structured(
            system_instruction=REQUIREMENT_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=RequirementAgentOutput,
            temperature=0.2,
        )
