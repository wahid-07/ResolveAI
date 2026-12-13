import pytest

from app.api.routes.knowledge import get_knowledge_service
from app.core.config import settings
from app.main import app
from app.services.ai.gemini_client import (
    AIConfigurationError,
    GeminiCallResult,
    GeminiClient,
)
from app.services.knowledge.chunker import chunk_text
from app.services.knowledge.embedding_service import (
    EmbeddingDimensionError,
    EmbeddingService,
)
from app.services.knowledge.knowledge_service import KnowledgeService
from app.services.knowledge.schemas import RAGAnswerOutput
from tests.conftest import make_user


class StubEmbeddingService(EmbeddingService):
    def __init__(self, dim: int = 4):
        super().__init__(api_key="stub-embed", model_name="stub-embed-001")
        self.dim = dim

    async def embed_texts(self, texts, *, expected_dim=None):
        if expected_dim is not None and expected_dim != self.dim:
            raise EmbeddingDimensionError("Dimension mismatch")
        vecs = []
        for t in texts:
            low = t.lower()
            v = [
                1.0 if ("collection" in low or "dashboard" in low or "cancelled" in low) else 0.1,
                1.0 if ("productivity" in low or "agent" in low) else 0.1,
                1.0 if ("export" in low or "compliance" in low or "report" in low) else 0.1,
                0.5,
            ]
            vecs.append(v[: self.dim])
        return vecs


class StubRAGGemini(GeminiClient):
    def __init__(self, answer_out: RAGAnswerOutput):
        super().__init__(api_key="stub-rag")
        self.answer_out = answer_out

    async def generate_structured(
        self, *, system_instruction, user_prompt, response_schema, temperature=0.1
    ):
        return GeminiCallResult(
            parsed=self.answer_out,
            model_name="mock-gemini-3.5-flash-lite",
            latency_ms=10,
            token_usage={"total_token_count": 150},
        )


def test_chunker_preserves_headings_and_rejects_empty():
    with pytest.raises(ValueError):
        chunk_text("   ")
    chunks = chunk_text(
        "# Section A\nFirst paragraph with enough details for chunking.\n\n"
        "# Section B\nSecond paragraph with enough details for chunking."
    )
    assert len(chunks) == 2
    assert chunks[0].section_title == "Section A"
    assert chunks[1].section_title == "Section B"


@pytest.mark.anyio
async def test_embedding_service_missing_key_and_dimension_check():
    no_key = EmbeddingService(api_key="")
    with pytest.raises(AIConfigurationError):
        await no_key.embed_texts(["hello"])

    stub = StubEmbeddingService(dim=4)
    with pytest.raises(EmbeddingDimensionError):
        await stub.embed_texts(["hello"], expected_dim=8)


def test_knowledge_ingestion_rag_permissions_feedback_and_conflicts(client, db_session):
    _, user_token = make_user(
        db_session, name="K User", email="kuser@example.com", role="user"
    )
    _, dev_token = make_user(
        db_session, name="K Dev", email="kdev@example.com", role="developer"
    )
    _, other_token = make_user(
        db_session, name="Other", email="kother@example.com", role="user"
    )

    rag_out = RAGAnswerOutput(
        answer="Previously, collection dashboard totals were wrong because cancelled payments were included.",
        retrieved_sources=["Sandbox Collection Bug"],
        supporting_evidence=["Filter strictly for status == 'collected'"],
        source_versions=["v1"],
        source_timestamps=["2026-12-12"],
        confidence=0.93,
    )
    svc = KnowledgeService(
        gemini_client=StubRAGGemini(rag_out),
        embedding_service=StubEmbeddingService(),
    )
    app.dependency_overrides[get_knowledge_service] = lambda: svc
    try:
        # 1. Create & ingest public resolved bug
        s1 = client.post(
            "/api/v1/knowledge/sources",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "source_type": "resolved_bug",
                "title": "Sandbox Collection Bug",
                "content": "# Root Cause\nCollection dashboard included cancelled payments.",
                "visibility": "public",
            },
        )
        assert s1.status_code == 201
        s1_id = s1.json()["id"]

        ing = client.post(
            f"/api/v1/knowledge/sources/{s1_id}/ingest",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert ing.status_code == 200
        assert ing.json()["ingestion_status"] == "indexed"

        # Restricted source invisible to other users
        s_priv = client.post(
            "/api/v1/knowledge/sources",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "source_type": "business_rule",
                "title": "Private Rule",
                "content": "Restricted collection policy.",
                "visibility": "restricted",
            },
        ).json()["id"]
        assert (
            client.get(
                f"/api/v1/knowledge/sources/{s_priv}",
                headers={"Authorization": f"Bearer {other_token}"},
            ).status_code
            == 403
        )

        # 2. Grounded RAG query retrieves public bug
        ask_res = client.post(
            "/api/v1/knowledge/ask",
            headers={"Authorization": f"Bearer {other_token}"},
            json={"query": "Why did collection dashboard show wrong numbers?"},
        )
        assert ask_res.status_code == 200
        data = ask_res.json()
        assert len(data["chunks"]) == 1
        assert "Sandbox Collection Bug" in data["rag_answer"]["retrieved_sources"]

        # 3. Human Feedback & RBAC review
        fb = client.post(
            "/api/v1/knowledge/feedback",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "source_id": s1_id,
                "feedback_type": "classification_correction",
                "original_decision": "bug",
                "human_correction": "configuration_operational",
                "explanation": "Actually a config rule.",
            },
        )
        assert fb.status_code == 201
        fb_id = fb.json()["id"]
        assert fb.json()["review_status"] == "pending"

        # Normal user cannot approve feedback
        assert (
            client.post(
                f"/api/v1/knowledge/feedback/{fb_id}/review",
                headers={"Authorization": f"Bearer {user_token}"},
                json={"review_status": "approved"},
            ).status_code
            == 403
        )
        # Developer can approve
        assert (
            client.post(
                f"/api/v1/knowledge/feedback/{fb_id}/review",
                headers={"Authorization": f"Bearer {dev_token}"},
                json={"review_status": "approved"},
            ).json()["review_status"]
            == "approved"
        )

        # 4. Conflicting knowledge detection & resolution
        s2_id = client.post(
            "/api/v1/knowledge/sources",
            headers={"Authorization": f"Bearer {dev_token}"},
            json={
                "source_type": "business_rule",
                "title": "Compliance Export Rule",
                "content": "Only managers can export reports.",
            },
        ).json()["id"]

        conf = client.post(
            "/api/v1/knowledge/conflicts",
            headers={"Authorization": f"Bearer {dev_token}"},
            json={
                "source_a_id": s1_id,
                "source_b_id": s2_id,
                "description": "Older doc allows all agents; newer rule restricts to managers.",
            },
        )
        assert conf.status_code == 201
        conf_id = conf.json()["id"]

        rev = client.post(
            f"/api/v1/knowledge/conflicts/{conf_id}/review",
            headers={"Authorization": f"Bearer {dev_token}"},
            json={
                "winning_source_id": s2_id,
                "resolution_notes": "Newer compliance rule supersedes older doc.",
            },
        )
        assert rev.status_code == 200
        assert rev.json()["status"] == "resolved"
        assert (
            client.get(
                f"/api/v1/knowledge/sources/{s1_id}",
                headers={"Authorization": f"Bearer {dev_token}"},
            ).json()["validity_status"]
            == "superseded"
        )
    finally:
        app.dependency_overrides.pop(get_knowledge_service, None)


@pytest.mark.live_gemini
def test_live_gemini_embeddings_and_rag(client, db_session):
    if not settings.GEMINI_API_KEY.strip():
        pytest.skip("GEMINI_API_KEY not configured")

    _, token = make_user(db_session, name="Live RAG", email="liverag@example.com")
    s_id = client.post(
        "/api/v1/knowledge/sources",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "source_type": "resolved_bug",
            "title": "Live Collection Bug Summary",
            "content": "Collection dashboard summed cancelled payments with status != 'pending'. Fix: filter status == 'collected'.",
        },
    ).json()["id"]

    ing = client.post(
        f"/api/v1/knowledge/sources/{s_id}/ingest",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ing.status_code == 200
    assert ing.json()["ingestion_status"] == "indexed"

    ask = client.post(
        "/api/v1/knowledge/ask",
        headers={"Authorization": f"Bearer {token}"},
        json={"query": "Why did the collection dashboard include cancelled payments?"},
    )
    assert ask.status_code == 200
    assert len(ask.json()["chunks"]) >= 1
    assert ask.json()["rag_answer"]["answer"]


def test_knowledge_conflict_blocks_unauthorized_restricted_sources(client, db_session):
    owner, owner_token = make_user(
        db_session, name="K Owner", email="kowner_sec@example.com", role="user"
    )
    _, other_token = make_user(
        db_session, name="K Other", email="kother_sec@example.com", role="user"
    )

    pub_id = client.post(
        "/api/v1/knowledge/sources",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "source_type": "business_rule",
            "title": "Public Rule",
            "content": "Public rule text.",
            "visibility": "public",
        },
    ).json()["id"]

    priv_id = client.post(
        "/api/v1/knowledge/sources",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "source_type": "business_rule",
            "title": "Restricted Rule",
            "content": "Confidential policy text.",
            "visibility": "restricted",
        },
    ).json()["id"]

    # Unauthorized user cannot create conflict referencing restricted source
    forbidden = client.post(
        "/api/v1/knowledge/conflicts",
        headers={"Authorization": f"Bearer {other_token}"},
        json={
            "source_a_id": pub_id,
            "source_b_id": priv_id,
            "description": "Cross-user probe",
        },
    )
    assert forbidden.status_code == 403

    # Owner can create conflict, and other_token cannot see it in list
    created = client.post(
        "/api/v1/knowledge/conflicts",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "source_a_id": pub_id,
            "source_b_id": priv_id,
            "description": "Owner conflict",
        },
    )
    assert created.status_code == 201
    conflict_id = created.json()["id"]

    other_list = client.get(
        "/api/v1/knowledge/conflicts",
        headers={"Authorization": f"Bearer {other_token}"},
    ).json()
    assert all(c["id"] != conflict_id for c in other_list)

    owner_list = client.get(
        "/api/v1/knowledge/conflicts",
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    assert any(c["id"] == conflict_id for c in owner_list)
