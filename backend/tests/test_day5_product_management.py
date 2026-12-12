import pytest

from app.api.routes.product_requirements import get_product_agent
from app.core.config import settings
from app.main import app
from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.product_management.product_agent import ProductAgent
from app.services.product_management.schemas import (
    AcceptanceCriterion,
    BusinessAnalysisOutput,
    ConflictAnalysisOutput,
    ConflictResolutionOption,
    DependencyItem,
    EdgeCaseItem,
    GeneratedPRDOutput,
    GeneratedTicketsOutput,
    RequirementSpec,
    SolutionAlternative,
    SolutionChallengeOutput,
    SuccessMetric,
    SuccessMetricsListOutput,
    TicketSpec,
)
from tests.conftest import make_user


class ScriptedProductGemini(GeminiClient):
    def __init__(self, responses: list):
        super().__init__(api_key="scripted-pm")
        self._responses = list(responses)

    async def generate_structured(
        self, *, system_instruction, user_prompt, response_schema, temperature=0.2
    ):
        return GeminiCallResult(
            parsed=self._responses.pop(0),
            model_name="mock-gemini-3.5-flash-lite",
            latency_ms=12,
            token_usage={"total_token_count": 200},
        )


def test_scenario_1_prd_lifecycle_approval_and_tickets(client, db_session):
    pm_user, pm_token = make_user(
        db_session, name="PM Owner", email="pm_s1@example.com", role="user"
    )
    comp_user, comp_token = make_user(
        db_session, name="Compliance", email="comp_s1@example.com", role="developer"
    )

    ba_out = BusinessAnalysisOutput(
        business_problem="Agents spend excessive time manually updating records after calls.",
        affected_users=["Customer support agents"],
        user_pain_points=["Manual post-call data entry"],
        desired_outcomes=["Reduce manual wrap-up time"],
        confirmed_facts=["Goal is to improve agent productivity."],
        assumptions=["Call summaries may help if agents approve updates."],
        missing_information=["Current average handling time baseline"],
        follow_up_questions=["Which workflow takes the most agent time?"],
        confidence=0.72,
        ready_for_prd=True,
    )
    challenge_out = SolutionChallengeOutput(
        proposed_solution="Build an AI chatbot",
        assumptions_challenged=["A customer-facing chatbot does not fix internal post-call data entry."],
        disadvantages=["High integration effort without addressing agent wrap-up."],
        alternatives=[
            SolutionAlternative(
                solution_name="AI Call Summary & Record Update Suggestions",
                description="Generate draft summaries and suggested field updates for agent approval.",
                expected_benefit="Directly reduces manual post-call entry.",
                implementation_complexity="medium",
            )
        ],
        trade_off_summary="Call summarization targets the actual bottleneck more directly than a chatbot.",
        recommendation="Explore AI Call Summary & Record Update Suggestions.",
    )
    prd_out = GeneratedPRDOutput(
        title="AI Agent Call Assistance",
        executive_summary="Assist agents with call summaries and human-approved record updates.",
        business_problem="Agents spend too much time on manual post-call updates.",
        goals=["Reduce manual wrap-up effort"],
        non_goals=["Fully autonomous unapproved database writes"],
        target_users=["Support agents"],
        functional_requirements=[
            RequirementSpec(
                req_key="REQ-1",
                description="Generate post-call summary draft for agent review.",
                priority="high",
            )
        ],
        acceptance_criteria=[
            AcceptanceCriterion(
                req_key="REQ-1",
                case_type="positive",
                given="an agent finishes a customer call",
                when="the summary is generated",
                then="the agent can review and approve updates before saving",
            )
        ],
        success_metrics=[
            SuccessMetric(
                metric_name="Average Handling Time",
                metric_type="outcome",
                measurement_method="Call center timer logs",
                baseline_value="pending_input",
                target_value="pending_input",
            )
        ],
        dependencies=[
            DependencyItem(description="Calling system transcript API", dependency_type="api")
        ],
        edge_cases=[
            EdgeCaseItem(
                scenario="Transcript unavailable",
                related_req_key="REQ-1",
                expected_handling="Allow manual summary entry",
            )
        ],
    )
    tickets_out = GeneratedTicketsOutput(
        tickets=[
            TicketSpec(
                title="Implement post-call summary draft endpoint",
                description="Create FastAPI endpoint to generate and store draft call summaries.",
                ticket_type="backend",
                priority="high",
                related_req_key="REQ-1",
                labels=["prd", "backend"],
            )
        ]
    )

    agent = ProductAgent(
        ScriptedProductGemini([ba_out, challenge_out, prd_out, tickets_out])
    )
    app.dependency_overrides[get_product_agent] = lambda: agent
    try:
        create_res = client.post(
            "/api/v1/product-requirements",
            headers={"Authorization": f"Bearer {pm_token}"},
            json={
                "title": "Improve Agent Productivity",
                "business_problem": "We need AI to improve agent productivity.",
            },
        )
        assert create_res.status_code == 201
        prd_id = create_res.json()["prd"]["id"]

        assert (
            client.post(
                f"/api/v1/product-requirements/{prd_id}/analyze",
                headers={"Authorization": f"Bearer {pm_token}"},
            ).status_code
            == 200
        )

        chal_res = client.post(
            f"/api/v1/product-requirements/{prd_id}/challenge-solution",
            headers={"Authorization": f"Bearer {pm_token}"},
            json={"proposed_solution": "Build an AI chatbot"},
        )
        assert chal_res.status_code == 200
        assert (
            len(chal_res.json()["latest_version"]["document"]["solution_challenge"]["alternatives"])
            == 1
        )

        gen_res = client.post(
            f"/api/v1/product-requirements/{prd_id}/generate-prd",
            headers={"Authorization": f"Bearer {pm_token}"},
            json={},
        )
        assert gen_res.status_code == 200
        assert gen_res.json()["prd"]["status"] == "ready_for_review"

        # Cannot generate tickets before approval
        pre_ticket = client.post(
            f"/api/v1/product-requirements/{prd_id}/generate-tickets",
            headers={"Authorization": f"Bearer {pm_token}"},
        )
        assert pre_ticket.status_code == 409

        # Assign PM & Compliance stakeholders
        client.post(
            f"/api/v1/product-requirements/{prd_id}/stakeholders",
            headers={"Authorization": f"Bearer {pm_token}"},
            json={
                "user_id": str(pm_user.id),
                "stakeholder_role": "product_manager",
                "required_for_approval": True,
            },
        )
        client.post(
            f"/api/v1/product-requirements/{prd_id}/stakeholders",
            headers={"Authorization": f"Bearer {pm_token}"},
            json={
                "user_id": str(comp_user.id),
                "stakeholder_role": "compliance_reviewer",
                "required_for_approval": True,
            },
        )

        # Single approval keeps status in_review
        r1 = client.post(
            f"/api/v1/product-requirements/{prd_id}/reviews",
            headers={"Authorization": f"Bearer {pm_token}"},
            json={"approval_status": "approved", "feedback": "PM approved"},
        )
        assert r1.status_code == 200
        assert r1.json()["prd"]["status"] == "in_review"

        # Second required approval marks PRD approved
        r2 = client.post(
            f"/api/v1/product-requirements/{prd_id}/reviews",
            headers={"Authorization": f"Bearer {comp_token}"},
            json={"approval_status": "approved", "feedback": "Compliance approved"},
        )
        assert r2.status_code == 200
        assert r2.json()["prd"]["status"] == "approved"

        # Generate linked engineering tickets
        t_res = client.post(
            f"/api/v1/product-requirements/{prd_id}/generate-tickets",
            headers={"Authorization": f"Bearer {pm_token}"},
        )
        assert t_res.status_code == 201
        assert len(t_res.json()) == 1
        assert t_res.json()[0]["requirement_key"] == "REQ-1"
    finally:
        app.dependency_overrides.pop(get_product_agent, None)


def test_scenario_2_and_3_conflicts_versioning_and_reapproval(client, db_session):
    owner, owner_token = make_user(
        db_session, name="PRD Owner", email="own_s2@example.com", role="user"
    )
    _, outsider_token = make_user(
        db_session, name="Outsider", email="out_s2@example.com", role="user"
    )

    conflict_out = ConflictAnalysisOutput(
        conflict_detected=True,
        conflict_type="compliance_vs_feature",
        description="Business wants CSV export; Compliance forbids downloading sensitive customer data.",
        impact="Blocks release until data masking or role restriction is agreed.",
        severity="high",
        resolution_options=[
            ConflictResolutionOption(
                option_title="Masked/Aggregated Export for Managers Only",
                description="Allow CSV export only for managers with PII masked.",
                trade_offs="Limits agent self-service but satisfies data protection.",
                compliance_note="Requires compliance sign-off.",
            )
        ],
    )
    metrics_out = SuccessMetricsListOutput(
        metrics=[
            SuccessMetric(
                metric_name="Report Export Adoption",
                metric_type="output",
                measurement_method="Audit log export count",
                baseline_value="pending_input",
                target_value="pending_input",
            )
        ]
    )

    agent = ProductAgent(ScriptedProductGemini([conflict_out, metrics_out]))
    app.dependency_overrides[get_product_agent] = lambda: agent
    try:
        prd_id = client.post(
            "/api/v1/product-requirements",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={
                "title": "Customer Report Export",
                "business_problem": "Managers and agents need report visibility.",
            },
        ).json()["prd"]["id"]

        client.post(
            f"/api/v1/product-requirements/{prd_id}/stakeholders",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={
                "user_id": str(owner.id),
                "stakeholder_role": "business_owner",
                "required_for_approval": True,
            },
        )

        # Record conflict
        c_res = client.post(
            f"/api/v1/product-requirements/{prd_id}/conflicts",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={
                "requirement_a": "Agents should be able to download customer reports.",
                "stakeholder_a": "Business Team",
                "requirement_b": "Customer reports must not be downloadable due to data protection.",
                "stakeholder_b": "Compliance Team",
            },
        )
        assert c_res.status_code == 201
        conflict_id = c_res.json()["id"]

        # Unresolved conflict blocks approval
        blocked_approve = client.post(
            f"/api/v1/product-requirements/{prd_id}/reviews",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={"approval_status": "approved"},
        )
        assert blocked_approve.status_code == 409

        # Outsider cannot resolve conflict
        assert (
            client.post(
                f"/api/v1/conflicts/{conflict_id}/resolve",
                headers={"Authorization": f"Bearer {outsider_token}"},
                json={
                    "selected_resolution": "Allow everyone",
                    "rationale": "Unauthorized attempt",
                },
            ).status_code
            == 403
        )

        # Owner resolves conflict -> creates new PRD version & decision log, preserves original requirements
        res_out = client.post(
            f"/api/v1/conflicts/{conflict_id}/resolve",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={
                "selected_resolution": "Masked/Aggregated Export for Managers Only",
                "rationale": "Balances operational reporting with PII protection.",
                "updated_requirement_text": "Only managers can export masked aggregated reports.",
            },
        )
        assert res_out.status_code == 200
        detail = res_out.json()
        assert detail["prd"]["current_version"] == 2
        assert len(detail["versions"]) == 2
        assert detail["conflicts"][0]["status"] == "resolved"
        assert detail["conflicts"][0]["requirement_a"].startswith("Agents should")
        assert detail["conflicts"][0]["requirement_b"].startswith("Customer reports")
        assert len(detail["decisions"]) == 1

        # Scenario 4: Missing metrics stay pending_input
        m_res = client.post(
            f"/api/v1/product-requirements/{prd_id}/generate-metrics",
            headers={"Authorization": f"Bearer {owner_token}"},
        )
        assert m_res.status_code == 200
        metrics = m_res.json()["latest_version"]["document"]["success_metrics"]
        assert metrics[0]["baseline_value"] == "pending_input"
        assert metrics[0]["target_value"] == "pending_input"

        # Scenario 3: Approve then modify -> resets to changes_requested and increments version
        app_res = client.post(
            f"/api/v1/product-requirements/{prd_id}/reviews",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={"approval_status": "approved"},
        )
        assert app_res.json()["prd"]["status"] == "approved"

        patch_res = client.patch(
            f"/api/v1/product-requirements/{prd_id}",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={
                "change_summary": "Compliance restricted access to authorized agents only",
                "changed_sections": ["functional_requirements"],
            },
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["prd"]["status"] == "changes_requested"
        assert patch_res.json()["prd"]["current_version"] == 4
    finally:
        app.dependency_overrides.pop(get_product_agent, None)


@pytest.mark.live_gemini
def test_live_gemini_business_analysis_and_challenge(client, db_session):
    if not settings.GEMINI_API_KEY.strip():
        pytest.skip("GEMINI_API_KEY not configured")

    _, token = make_user(db_session, name="Live PM", email="live_pm@example.com")
    prd_id = client.post(
        "/api/v1/product-requirements",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Improve Agent Productivity",
            "business_problem": "We need AI to improve agent productivity.",
        },
    ).json()["prd"]["id"]

    res = client.post(
        f"/api/v1/product-requirements/{prd_id}/analyze",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    ba = res.json()["latest_version"]["document"]["business_analysis"]
    assert ba["business_problem"]
    assert len(ba["missing_information"]) >= 1
