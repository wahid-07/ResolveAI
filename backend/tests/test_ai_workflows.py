import pytest

from app.api.routes.conversations import get_orchestrator
from app.core.config import settings
from app.main import app
from app.models.issue import Issue
from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.ai.orchestrator import AIOrchestrator
from app.services.ai.schemas import (
    ClassificationAgentOutput,
    ClassificationCategory,
    RequirementAgentOutput,
    RequirementState,
)
from tests.conftest import make_user


class ScriptedGeminiClient(GeminiClient):
    """Deterministic test double returning queued RequirementAgentOutput / ClassificationAgentOutput."""

    def __init__(self, responses: list):
        super().__init__(api_key="test-key")
        self._responses = list(responses)
        self.prompts_seen: list[str] = []

    async def generate_structured(
        self, *, system_instruction, user_prompt, response_schema, temperature=0.2
    ):
        self.prompts_seen.append(user_prompt)
        parsed = self._responses.pop(0)
        return GeminiCallResult(
            parsed=parsed,
            model_name="mock-gemini-2.5-flash",
            latency_ms=15,
            token_usage={"prompt_token_count": 100, "candidates_token_count": 50, "total_token_count": 150},
        )


def test_requirement_gathering_ambiguous_bug_and_followup(client, db_session):
    _, token = make_user(db_session, name="Req User", email="req1@example.com")
    conv_id = client.post(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Dashboard issue"},
    ).json()["id"]

    turn1_req = RequirementAgentOutput(
        assistant_reply="Which collection metric is incorrect — total collected amount, pending amount, or recovery percentage?",
        next_question="Which collection metric is incorrect?",
        requirement_state=RequirementState(
            intent="report_dashboard_discrepancy",
            problem_statement="Collection dashboard is showing incorrect numbers.",
            affected_module="collection_dashboard",
            known_facts=["Collection dashboard displays incorrect numbers."],
            missing_information=["Specific metric", "Expected vs actual value"],
            completeness_score=30,
            ready_for_classification=False,
        ),
    )
    turn2_req = RequirementAgentOutput(
        assistant_reply="Got it, the total collected amount is incorrect. What value is displayed vs what do you expect?",
        next_question="What value is displayed vs expected?",
        requirement_state=RequirementState(
            intent="report_dashboard_discrepancy",
            problem_statement="Collection dashboard total collected amount is incorrect.",
            affected_module="collection_dashboard",
            known_facts=[
                "Collection dashboard displays incorrect numbers.",
                "Total collected amount is the incorrect metric.",
            ],
            asked_questions=["Which collection metric is incorrect?"],
            answered_questions=["Total collected amount is incorrect."],
            missing_information=["Expected vs actual value"],
            completeness_score=55,
            ready_for_classification=False,
        ),
    )

    scripted = ScriptedGeminiClient([turn1_req, turn2_req])
    app.dependency_overrides[get_orchestrator] = lambda: AIOrchestrator(scripted)
    try:
        r1 = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            json={"content": "The collection dashboard is showing incorrect numbers."},
        )
        assert r1.status_code == 201
        d1 = r1.json()
        assert d1["workflow_stage"] == "gathering_requirements"
        assert d1["classification"] is None
        assert d1["completeness_score"] == 30
        assert "metric" in d1["follow_up_question"].lower()

        r2 = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            json={"content": "The total collected amount is incorrect."},
        )
        assert r2.status_code == 201
        d2 = r2.json()
        assert d2["completeness_score"] == 55
        assert "Which collection metric" not in d2["follow_up_question"]
        assert "Total collected amount" in " ".join(d2["requirement_state"]["known_facts"])
    finally:
        app.dependency_overrides.pop(get_orchestrator, None)


def test_requirement_gathering_ambiguous_productivity_request(client, db_session):
    _, token = make_user(db_session, name="PM User", email="pm1@example.com")
    conv_id = client.post(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Productivity"},
    ).json()["id"]

    req_out = RequirementAgentOutput(
        assistant_reply="Which daily workflow currently takes up most of your agents' time?",
        next_question="Which daily workflow currently takes up most of your agents' time?",
        requirement_state=RequirementState(
            intent="improve_agent_productivity",
            problem_statement="Need to improve agent productivity.",
            known_facts=["Goal is to improve agent productivity."],
            missing_information=["Bottleneck workflow", "Target metric"],
            completeness_score=25,
            ready_for_classification=False,
        ),
    )
    app.dependency_overrides[get_orchestrator] = lambda: AIOrchestrator(
        ScriptedGeminiClient([req_out])
    )
    try:
        res = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            json={"content": "We need AI to improve agent productivity."},
        )
        assert res.status_code == 201
        data = res.json()
        assert data["workflow_stage"] == "gathering_requirements"
        assert data["classification"] is None
        assert "chatbot" not in data["assistant_message"]["content"].lower()
    finally:
        app.dependency_overrides.pop(get_orchestrator, None)


@pytest.mark.parametrize(
    "category",
    [
        ClassificationCategory.BUG,
        ClassificationCategory.FEATURE,
        ClassificationCategory.ENHANCEMENT,
        ClassificationCategory.CONFIGURATION_OPERATIONAL,
    ],
)
def test_classification_categories(client, db_session, category):
    _, token = make_user(
        db_session, name="Cls User", email=f"cls_{category.value}@example.com"
    )
    conv_id = client.post(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": f"Test {category.value}"},
    ).json()["id"]

    req_out = RequirementAgentOutput(
        assistant_reply="Understood, classifying your request.",
        requirement_state=RequirementState(
            intent="test_intent",
            problem_statement="Clear request statement.",
            known_facts=["Clear user-provided detail."],
            completeness_score=90,
            ready_for_classification=True,
        ),
    )
    cls_out = ClassificationAgentOutput(
        category=category,
        confidence=0.92,
        reasoning=f"Classified as {category.value} based on evidence.",
        supporting_evidence=["Clear user-provided detail."],
        next_action=f"Proceed with {category.value} workflow",
        assistant_reply=f"Classified as {category.value}.",
    )

    app.dependency_overrides[get_orchestrator] = lambda: AIOrchestrator(
        ScriptedGeminiClient([req_out, cls_out])
    )
    try:
        res = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            json={"content": "Detailed request"},
        )
        assert res.status_code == 201
        data = res.json()
        assert data["classification"] == category.value
        assert data["workflow_stage"] == "classified"
        assert data["classification_confidence"] == 0.92
    finally:
        app.dependency_overrides.pop(get_orchestrator, None)


def test_duplicate_detection_and_classification_revision(client, db_session):
    user, token = make_user(db_session, name="Rev User", email="rev@example.com")
    existing_issue = Issue(
        title="Collection dashboard shows wrong total",
        description="Total collected amount includes cancelled payments.",
        category="bug",
        priority="high",
        status="open",
        created_by=user.id,
    )
    db_session.add(existing_issue)
    db_session.commit()
    db_session.refresh(existing_issue)

    conv_id = client.post(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "7 PM calling restriction"},
    ).json()["id"]

    # Turn 1: Initial classification as bug
    t1_req = RequirementAgentOutput(
        assistant_reply="Checking calling behavior.",
        requirement_state=RequirementState(
            intent="report_calling_block",
            problem_statement="Agents cannot call customers after 7 PM.",
            known_facts=["System blocks calls after 7 PM."],
            completeness_score=88,
            ready_for_classification=True,
        ),
    )
    t1_cls = ClassificationAgentOutput(
        category=ClassificationCategory.BUG,
        confidence=0.75,
        reasoning="Appears to be an unexpected calling restriction.",
        supporting_evidence=["System blocks calls after 7 PM."],
        next_action="Verify calling rules and compliance config",
        assistant_reply="Initially classified as a potential bug pending config check.",
    )

    # Turn 2: New evidence -> revised to configuration_operational
    t2_req = RequirementAgentOutput(
        assistant_reply="Updating classification with compliance evidence.",
        requirement_state=RequirementState(
            intent="report_calling_block",
            problem_statement="Agents cannot call customers after 7 PM due to compliance.",
            known_facts=[
                "System blocks calls after 7 PM.",
                "This is an intentional compliance restriction.",
            ],
            completeness_score=95,
            ready_for_classification=True,
        ),
    )
    t2_cls = ClassificationAgentOutput(
        category=ClassificationCategory.CONFIGURATION_OPERATIONAL,
        confidence=0.96,
        reasoning="Intentional compliance restriction, not a software defect.",
        supporting_evidence=["This is an intentional compliance restriction."],
        revision_reason="User confirmed 7 PM block is an intentional compliance rule.",
        related_issue_ids=[str(existing_issue.id)],
        next_action="Document compliance rule for agents",
        assistant_reply="Revised classification to configuration_operational.",
    )

    orchestrator = AIOrchestrator(
        ScriptedGeminiClient([t1_req, t1_cls, t2_req, t2_cls])
    )
    app.dependency_overrides[get_orchestrator] = lambda: orchestrator
    try:
        r1 = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            json={"content": "The system is not allowing agents to call customers after 7 PM."},
        )
        assert r1.status_code == 201
        assert r1.json()["classification"] == "bug"

        r2 = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            json={"content": "Actually, this is an intentional compliance restriction."},
        )
        assert r2.status_code == 201
        d2 = r2.json()
        assert d2["classification"] == "configuration_operational"
        assert d2["classification_revised"] is True

        hist_res = client.get(
            f"/api/v1/conversations/{conv_id}/classification-history",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert hist_res.status_code == 200
        hist = hist_res.json()
        assert len(hist) == 2
        assert hist[0]["previous_category"] is None
        assert hist[0]["new_category"] == "bug"
        assert hist[1]["previous_category"] == "bug"
        assert hist[1]["new_category"] == "configuration_operational"
        assert "compliance" in hist[1]["reason"].lower()
    finally:
        app.dependency_overrides.pop(get_orchestrator, None)


def test_workflow_endpoints_ownership_security(client, db_session):
    _, u1_token = make_user(db_session, name="Sec U1", email="secu1@example.com")
    _, u2_token = make_user(db_session, name="Sec U2", email="secu2@example.com")

    conv_id = client.post(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {u1_token}"},
        json={"title": "Private AI chat"},
    ).json()["id"]

    assert (
        client.get(
            f"/api/v1/conversations/{conv_id}/workflow",
            headers={"Authorization": f"Bearer {u2_token}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/conversations/{conv_id}/classification-history",
            headers={"Authorization": f"Bearer {u2_token}"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/conversations/{conv_id}/reclassify",
            headers={"Authorization": f"Bearer {u2_token}"},
            json={"reason_hint": "Unauthorized reclassify"},
        ).status_code
        == 403
    )


@pytest.mark.live_gemini
def test_live_gemini_requirement_gathering(client, db_session):
    if not settings.GEMINI_API_KEY.strip():
        pytest.skip("GEMINI_API_KEY not configured")

    _, token = make_user(db_session, name="Live User", email="live@example.com")
    conv_id = client.post(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Live Gemini test"},
    ).json()["id"]

    res = client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        headers={"Authorization": f"Bearer {token}"},
        json={"content": "The collection dashboard is showing incorrect numbers."},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["assistant_message"]["content"]
    assert data["completeness_score"] >= 0
