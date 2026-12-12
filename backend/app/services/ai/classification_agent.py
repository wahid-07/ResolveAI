from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.issue import Issue
from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.ai.prompt_manager import (
    CLASSIFICATION_SYSTEM_PROMPT,
    build_classification_prompt,
)
from app.services.ai.schemas import ClassificationAgentOutput, RequirementState


class ClassificationAgent:
    """Classifies requests with explainable reasoning, duplicate detection, and revision support."""

    def __init__(self, gemini_client: GeminiClient):
        self.gemini_client = gemini_client

    def find_candidate_issues(
        self,
        db: Session,
        *,
        query_text: str,
        limit: int = 8,
    ) -> list[dict[str, str]]:
        issues = db.scalars(
            select(Issue).order_by(Issue.created_at.desc()).limit(50)
        ).all()
        if not issues:
            return []

        tokens = {
            t.strip(".,!?\"'()").lower()
            for t in query_text.split()
            if len(t.strip(".,!?\"'()")) >= 3
        }

        scored: list[tuple[int, Issue]] = []
        for issue in issues:
            haystack = f"{issue.title} {issue.description}".lower()
            overlap = sum(1 for tok in tokens if tok in haystack)
            scored.append((overlap, issue))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        top_issues = [item[1] for item in scored[:limit]]

        return [
            {
                "id": str(issue.id),
                "title": issue.title,
                "description": issue.description[:300],
                "category": issue.category,
                "status": issue.status,
            }
            for issue in top_issues
        ]

    async def classify(
        self,
        db: Session,
        *,
        latest_message: str,
        history: list[dict[str, str]],
        requirement_state: RequirementState,
        previous_classification: str | None = None,
    ) -> GeminiCallResult:
        search_text = " ".join(
            [
                latest_message,
                requirement_state.problem_statement,
                requirement_state.affected_module,
            ]
        ).strip()
        candidates = self.find_candidate_issues(db, query_text=search_text)

        prompt = build_classification_prompt(
            latest_message=latest_message,
            history=history,
            requirement_state=requirement_state,
            previous_classification=previous_classification,
            candidate_issues=candidates,
        )
        return await self.gemini_client.generate_structured(
            system_instruction=CLASSIFICATION_SYSTEM_PROMPT,
            user_prompt=prompt,
            response_schema=ClassificationAgentOutput,
            temperature=0.1,
        )
