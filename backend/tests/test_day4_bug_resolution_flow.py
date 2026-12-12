import pytest

from app.api.routes.investigations import (
    get_fix_agent,
    get_investigation_orchestrator,
    get_recovery_manager,
)
from app.core.config import settings
from app.main import app
from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.bug_resolution.fix_agent import FixAgent
from app.services.bug_resolution.investigation_orchestrator import (
    InvestigationOrchestrator,
)
from app.services.bug_resolution.recovery_manager import RecoveryManager
from app.services.bug_resolution.schemas import (
    FixProposalOutput,
    RecoveryAnalysisOutput,
    RootCauseAnalysisOutput,
)
from tests.conftest import make_user


class ScriptedBugGemini(GeminiClient):
    def __init__(self, responses: list):
        super().__init__(api_key="scripted-key")
        self._responses = list(responses)

    async def generate_structured(
        self, *, system_instruction, user_prompt, response_schema, temperature=0.1
    ):
        return GeminiCallResult(
            parsed=self._responses.pop(0),
            model_name="mock-gemini-3.5-flash-lite",
            latency_ms=10,
            token_usage={"total_token_count": 120},
        )


def test_scenario_1_and_4_autonomous_resolution_with_rbac(client, db_session):
    _, user_token = make_user(
        db_session, name="Reporter", email="rep_s1@example.com", role="user"
    )
    _, admin_token = make_user(
        db_session, name="Admin", email="adm_s1@example.com", role="admin"
    )

    issue_res = client.post(
        "/api/v1/issues",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "title": "Collection dashboard is showing incorrect numbers",
            "description": "Total collected shows 12000 instead of 10000.",
            "issue_type": "bug",
            "priority": "high",
            "expected_behavior": "10000.0",
            "actual_behavior": "12000.0",
        },
    )
    assert issue_res.status_code == 201
    issue_id = issue_res.json()["id"]

    rca_out = RootCauseAnalysisOutput(
        summary="metrics_service.py includes cancelled payments when summing total_collected.",
        confirmed_root_cause="calculate_dashboard_metrics filters r.status != 'pending' instead of r.status == 'collected'.",
        supporting_evidence=[
            "app/services/metrics_service.py: collected_records = [r for r in records if r.status != \"pending\"]",
            "API /api/dashboard/metrics returned total_collected=12000.0",
        ],
        affected_components=["sandbox_app.metrics_service"],
        affected_files=["app/services/metrics_service.py"],
        reproduction_steps=["GET /api/dashboard/metrics", "Run pytest in sandbox_app"],
        impact="Dashboard overstates collections by cancelled payment amounts.",
        confidence=0.95,
        recommended_fix="Filter strictly for r.status == 'collected'.",
    )
    fix_out = FixProposalOutput(
        root_cause_summary="Exclude cancelled records from total_collected.",
        target_file="app/services/metrics_service.py",
        search_snippet='    collected_records = [r for r in records if r.status != "pending"]',
        replacement_snippet='    collected_records = [r for r in records if r.status == "collected"]',
        explanation="Filter strictly for records with status == 'collected'.",
        expected_result="total_collected becomes 10000.0 and sandbox pytest passes.",
        risks=["Low risk; isolated to collected_records list comprehension."],
        test_plan="Run pytest_sandbox in isolated working copy.",
        rollback_plan="Revert line in app/services/metrics_service.py.",
    )

    mock_gemini = ScriptedBugGemini([rca_out, fix_out])
    app.dependency_overrides[get_investigation_orchestrator] = (
        lambda: InvestigationOrchestrator(gemini_client=mock_gemini)
    )
    app.dependency_overrides[get_fix_agent] = lambda: FixAgent(
        gemini_client=mock_gemini
    )
    try:
        # 1. Start Investigation
        inv_res = client.post(
            f"/api/v1/issues/{issue_id}/investigations",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert inv_res.status_code == 201
        inv_data = inv_res.json()
        inv_id = inv_data["investigation"]["id"]
        assert inv_data["investigation"]["status"] == "root_cause_identified"
        assert len(inv_data["evidence"]) >= 4

        # 2. Baseline tests reproduce the failing bug
        base_test = client.post(
            f"/api/v1/investigations/{inv_id}/run-tests",
            headers={"Authorization": f"Bearer {user_token}"},
            json={},
        )
        assert base_test.status_code == 200
        assert base_test.json()["passed"] is False

        # 3. Propose Fix
        prop_res = client.post(
            f"/api/v1/investigations/{inv_id}/propose-fix",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"target_file": "app/services/metrics_service.py"},
        )
        assert prop_res.status_code == 201
        prop_id = prop_res.json()["id"]
        assert prop_res.json()["approval_status"] == "pending"

        # 4. Scenario 5: Reject unsafe production path
        bad_prop = client.post(
            f"/api/v1/investigations/{inv_id}/propose-fix",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"target_file": "../backend/app/main.py"},
        )
        assert bad_prop.status_code == 400

        # 5. Scenario 4: Normal user CANNOT approve fix (403)
        user_approve = client.post(
            f"/api/v1/investigations/{inv_id}/approve-fix",
            headers={"Authorization": f"Bearer {user_token}"},
            json={"fix_proposal_id": prop_id, "decision": "approved"},
        )
        assert user_approve.status_code == 403

        # 6. Admin approves fix
        adm_approve = client.post(
            f"/api/v1/investigations/{inv_id}/approve-fix",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"fix_proposal_id": prop_id, "decision": "approved"},
        )
        assert adm_approve.status_code == 200
        assert adm_approve.json()["approval_status"] == "approved"

        # 7. Run tests on approved fix in isolated sandbox -> PASSES + PR prepared
        fix_test = client.post(
            f"/api/v1/investigations/{inv_id}/run-tests",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"fix_proposal_id": prop_id},
        )
        assert fix_test.status_code == 200
        assert fix_test.json()["passed"] is True
        assert fix_test.json()["exit_code"] == 0

        detail = client.get(
            f"/api/v1/investigations/{inv_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        ).json()
        assert detail["investigation"]["status"] == "fix_validated"
        assert detail["investigation"]["pr_details"]["pr_url"] is None
        assert "fix/issue-" in detail["investigation"]["pr_details"]["branch_name"]
    finally:
        app.dependency_overrides.pop(get_investigation_orchestrator, None)
        app.dependency_overrides.pop(get_fix_agent, None)


def test_scenario_2_insufficient_evidence(client, db_session):
    _, token = make_user(db_session, name="Slow User", email="slow@example.com")
    issue_id = client.post(
        "/api/v1/issues",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Dashboard is sometimes slow",
            "description": "Sometimes it feels sluggish.",
            "issue_type": "bug",
        },
    ).json()["id"]

    rca_out = RootCauseAnalysisOutput(
        summary="Insufficient evidence to confirm a root cause.",
        confirmed_root_cause=None,
        potential_root_causes=["Possible unindexed query under heavy load"],
        supporting_evidence=[],
        confidence=0.25,
        unresolved_questions=["Which endpoint or time window is slow?"],
        requires_human_review=True,
    )
    app.dependency_overrides[get_investigation_orchestrator] = (
        lambda: InvestigationOrchestrator(gemini_client=ScriptedBugGemini([rca_out]))
    )
    try:
        res = client.post(
            f"/api/v1/issues/{issue_id}/investigations",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 201
        inv = res.json()["investigation"]
        assert inv["status"] == "insufficient_evidence"
        assert inv["is_root_cause_confirmed"] is False
    finally:
        app.dependency_overrides.pop(get_investigation_orchestrator, None)


def test_scenario_3_failed_fix_recovery_and_escalation(client, db_session):
    _, admin_token = make_user(
        db_session, name="Rec Admin", email="recadm@example.com", role="admin"
    )
    issue_id = client.post(
        "/api/v1/issues",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "title": "Collection dashboard wrong numbers",
            "description": "Total collected is off.",
            "issue_type": "bug",
        },
    ).json()["id"]

    rca_out = RootCauseAnalysisOutput(
        summary="Aggregation bug in metrics_service.py",
        confirmed_root_cause="Wrong filter on collection_records.",
        confidence=0.8,
        recommended_fix="Adjust filter.",
    )
    bad_fix = FixProposalOutput(
        root_cause_summary="Try excluding all non-collected except pending.",
        target_file="app/services/metrics_service.py",
        search_snippet='    collected_records = [r for r in records if r.status != "pending"]',
        replacement_snippet='    collected_records = [r for r in records if r.status != "unknown"]',
        explanation="Attempt 1 filter adjustment.",
        expected_result="Tests pass.",
        test_plan="Run pytest.",
        rollback_plan="Revert line.",
    )
    rec_1 = RecoveryAnalysisOutput(
        failure_reason="Filter still includes cancelled records.",
        revised_assumptions=["Must filter strictly for status == 'collected'."],
        should_retry=True,
        revised_fix=FixProposalOutput(
            root_cause_summary="Filter strictly for collected.",
            target_file="app/services/metrics_service.py",
            search_snippet='    collected_records = [r for r in records if r.status != "pending"]',
            replacement_snippet='    collected_records = [r for r in records if r.status == "collected"]',
            explanation="Attempt 2 strict collected filter.",
            expected_result="Tests pass.",
            test_plan="Run pytest.",
            rollback_plan="Revert line.",
        ),
        recommended_engineer_action="Approve revised fix and re-run tests.",
    )

    rec_2 = RecoveryAnalysisOutput(
        failure_reason="Second attempt still failed validation.",
        revised_assumptions=["Escalation required."],
        should_retry=False,
        escalation_reason="Exhausted automated recovery strategies.",
        revised_fix=None,
        recommended_engineer_action="Engineer should manually inspect metrics_service.py.",
    )

    mock_gemini = ScriptedBugGemini([rca_out, bad_fix, rec_1, rec_2])
    app.dependency_overrides[get_investigation_orchestrator] = (
        lambda: InvestigationOrchestrator(gemini_client=mock_gemini)
    )
    app.dependency_overrides[get_fix_agent] = lambda: FixAgent(
        gemini_client=mock_gemini
    )
    app.dependency_overrides[get_recovery_manager] = lambda: RecoveryManager(
        gemini_client=mock_gemini
    )
    try:
        inv_id = client.post(
            f"/api/v1/issues/{issue_id}/investigations",
            headers={"Authorization": f"Bearer {admin_token}"},
        ).json()["investigation"]["id"]

        prop1_id = client.post(
            f"/api/v1/investigations/{inv_id}/propose-fix",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"target_file": "app/services/metrics_service.py"},
        ).json()["id"]

        client.post(
            f"/api/v1/investigations/{inv_id}/approve-fix",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"fix_proposal_id": prop1_id, "decision": "approved"},
        )

        # Bad fix fails tests
        fail_run = client.post(
            f"/api/v1/investigations/{inv_id}/run-tests",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"fix_proposal_id": prop1_id},
        )
        assert fail_run.status_code == 200
        assert fail_run.json()["passed"] is False

        # Retry proposes a new pending fix (requires fresh authorization!)
        retry_res = client.post(
            f"/api/v1/investigations/{inv_id}/retry",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert retry_res.status_code == 200
        proposals = retry_res.json()["fix_proposals"]
        assert len(proposals) == 2
        assert proposals[1]["approval_status"] == "pending"

        # Exhaust retry limit -> automatic escalation with report
        client.post(
            f"/api/v1/investigations/{inv_id}/retry",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        esc_res = client.post(
            f"/api/v1/investigations/{inv_id}/retry",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        # Note: 2nd retry called Gemini (or exhausted if > MAX_RECOVERY_ATTEMPTS=2)
        if esc_res.json()["investigation"]["status"] != "escalated":
            esc_res = client.post(
                f"/api/v1/investigations/{inv_id}/retry",
                headers={"Authorization": f"Bearer {admin_token}"},
            )
        assert esc_res.json()["investigation"]["status"] == "escalated"
        assert esc_res.json()["investigation"]["escalation_report"] is not None
    finally:
        app.dependency_overrides.pop(get_investigation_orchestrator, None)
        app.dependency_overrides.pop(get_fix_agent, None)
        app.dependency_overrides.pop(get_recovery_manager, None)


@pytest.mark.live_gemini
def test_live_gemini_sandbox_root_cause_analysis(client, db_session):
    if not settings.GEMINI_API_KEY.strip():
        pytest.skip("GEMINI_API_KEY not configured")

    _, token = make_user(
        db_session, name="Live RCA User", email="live_rca@example.com"
    )
    issue_id = client.post(
        "/api/v1/issues",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Collection dashboard is showing incorrect numbers",
            "description": "Dashboard shows 12000 instead of 10000.",
            "issue_type": "bug",
            "expected_behavior": "10000.0",
            "actual_behavior": "12000.0",
        },
    ).json()["id"]

    res = client.post(
        f"/api/v1/issues/{issue_id}/investigations",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201
    data = res.json()
    assert data["investigation"]["root_cause"]
    assert len(data["evidence"]) >= 4
