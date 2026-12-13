from app.api.routes.conversations import get_orchestrator
from app.main import app
from app.services.ai.gemini_client import GeminiCallResult, GeminiClient
from app.services.ai.orchestrator import AIOrchestrator
from app.services.ai.schemas import RequirementAgentOutput, RequirementState
from tests.conftest import make_user


class _StubGemini(GeminiClient):
    def __init__(self):
        super().__init__(api_key="stub-key")

    async def generate_structured(
        self, *, system_instruction, user_prompt, response_schema, temperature=0.2
    ):
        return GeminiCallResult(
            parsed=RequirementAgentOutput(
                assistant_reply="Which WhatsApp template or customer segment is affected?",
                next_question="Which customer segment is affected?",
                requirement_state=RequirementState(
                    intent="report_whatsapp_issue",
                    problem_statement="Customers not receiving WhatsApp messages.",
                    known_facts=["Customers are not receiving WhatsApp messages."],
                    completeness_score=35,
                    ready_for_classification=False,
                ),
            ),
            model_name="stub-gemini",
            latency_ms=5,
            token_usage={},
        )


def test_rbac_user_vs_admin_endpoints(client, db_session):
    _, user_token = make_user(
        db_session, name="Regular User", email="u1@example.com", role="user"
    )
    _, admin_token = make_user(
        db_session, name="Admin User", email="admin@example.com", role="admin"
    )

    forbidden = client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert forbidden.status_code == 403

    allowed = client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert allowed.status_code == 200
    assert len(allowed.json()) >= 2


def test_issues_crud_and_permissions(client, db_session):
    user1, u1_token = make_user(
        db_session, name="User One", email="issue_u1@example.com", role="user"
    )
    _, u2_token = make_user(
        db_session, name="User Two", email="issue_u2@example.com", role="user"
    )
    dev, dev_token = make_user(
        db_session, name="Dev One", email="dev1@example.com", role="developer"
    )
    _, admin_token = make_user(
        db_session, name="Admin", email="admin2@example.com", role="admin"
    )

    # User creates issue
    create_res = client.post(
        "/api/v1/issues",
        headers={"Authorization": f"Bearer {u1_token}"},
        json={
            "title": "Collection dashboard wrong numbers",
            "description": "Expected 10000 but dashboard shows 12000.",
            "issue_type": "bug",
            "priority": "high",
            "expected_behavior": "10000",
            "actual_behavior": "12000",
        },
    )
    assert create_res.status_code == 201
    issue_id = create_res.json()["id"]
    assert create_res.json()["created_by"] == str(user1.id)

    # Invalid issue data rejected
    invalid_res = client.post(
        "/api/v1/issues",
        headers={"Authorization": f"Bearer {u1_token}"},
        json={"title": "ab", "description": "no"},
    )
    assert invalid_res.status_code == 422

    # User 2 cannot access User 1's issue
    u2_get = client.get(
        f"/api/v1/issues/{issue_id}",
        headers={"Authorization": f"Bearer {u2_token}"},
    )
    assert u2_get.status_code == 403

    # Regular user cannot update status
    u1_patch_status = client.patch(
        f"/api/v1/issues/{issue_id}",
        headers={"Authorization": f"Bearer {u1_token}"},
        json={"status": "resolved"},
    )
    assert u1_patch_status.status_code == 403

    # Regular user and developer cannot assign issues
    u1_assign = client.patch(
        f"/api/v1/issues/{issue_id}",
        headers={"Authorization": f"Bearer {u1_token}"},
        json={"assigned_to": str(dev.id)},
    )
    assert u1_assign.status_code == 403

    # Admin assigns issue to developer
    assign_res = client.patch(
        f"/api/v1/issues/{issue_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"assigned_to": str(dev.id)},
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["assigned_to"] == str(dev.id)

    # Developer cannot reassign issue
    dev_assign = client.patch(
        f"/api/v1/issues/{issue_id}",
        headers={"Authorization": f"Bearer {dev_token}"},
        json={"assigned_to": None},
    )
    assert dev_assign.status_code == 403

    # Assigned developer updates status
    dev_patch = client.patch(
        f"/api/v1/issues/{issue_id}",
        headers={"Authorization": f"Bearer {dev_token}"},
        json={"status": "investigating"},
    )
    assert dev_patch.status_code == 200
    assert dev_patch.json()["status"] == "investigating"

    # Developer cannot delete issue
    dev_del = client.delete(
        f"/api/v1/issues/{issue_id}",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert dev_del.status_code == 403

    # Admin can delete issue
    admin_del = client.delete(
        f"/api/v1/issues/{issue_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_del.status_code == 204


def test_conversations_and_messages_ownership(client, db_session):
    _, u1_token = make_user(
        db_session, name="Chat U1", email="chat1@example.com", role="user"
    )
    _, u2_token = make_user(
        db_session, name="Chat U2", email="chat2@example.com", role="user"
    )

    conv_res = client.post(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {u1_token}"},
        json={"title": "WhatsApp delivery issue"},
    )
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["id"]

    app.dependency_overrides[get_orchestrator] = lambda: AIOrchestrator(
        _StubGemini()
    )
    try:
        msg_res = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {u1_token}"},
            json={"content": "Customers are not receiving WhatsApp messages."},
        )
        assert msg_res.status_code == 201
        assert msg_res.json()["user_message"]["sender"] == "user"
        assert msg_res.json()["assistant_message"]["sender"] == "assistant"
    finally:
        app.dependency_overrides.pop(get_orchestrator, None)

    history_res = client.get(
        f"/api/v1/conversations/{conv_id}/messages",
        headers={"Authorization": f"Bearer {u1_token}"},
    )
    assert history_res.status_code == 200
    assert len(history_res.json()) == 2

    # User 2 cannot read or post to User 1's conversation
    u2_read = client.get(
        f"/api/v1/conversations/{conv_id}/messages",
        headers={"Authorization": f"Bearer {u2_token}"},
    )
    assert u2_read.status_code == 403

    u2_post = client.post(
        f"/api/v1/conversations/{conv_id}/messages",
        headers={"Authorization": f"Bearer {u2_token}"},
        json={"content": "Unauthorized message"},
    )
    assert u2_post.status_code == 403
