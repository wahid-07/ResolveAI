import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from google.genai import errors as genai_errors

from app.api.routes.conversations import get_orchestrator
from app.main import app
from app.services.ai.gemini_client import (
    AIConfigurationError,
    AIRateLimitError,
    AIResponseValidationError,
    AITimeoutError,
    GeminiClient,
)
from app.services.ai.orchestrator import AIOrchestrator
from app.services.ai.schemas import RequirementAgentOutput
from tests.conftest import make_user


def test_gemini_client_initializes_without_key():
    client = GeminiClient(api_key="")
    assert client.is_configured is False


@pytest.mark.anyio
async def test_gemini_client_missing_key_raises():
    client = GeminiClient(api_key="")
    with pytest.raises(AIConfigurationError):
        await client.generate_structured(
            system_instruction="test",
            user_prompt="hello",
            response_schema=RequirementAgentOutput,
        )


@pytest.mark.anyio
async def test_gemini_client_timeout_raises():
    client = GeminiClient(api_key="dummy-key", timeout_seconds=0.01, max_retries=0)

    async def slow_call(*args, **kwargs):
        await asyncio.sleep(0.2)
        return SimpleNamespace(text="{}")

    client._client = MagicMock()
    client._client.aio.models.generate_content = slow_call

    with pytest.raises(AITimeoutError):
        await client.generate_structured(
            system_instruction="test",
            user_prompt="hello",
            response_schema=RequirementAgentOutput,
        )


@pytest.mark.anyio
async def test_gemini_client_invalid_json_raises():
    client = GeminiClient(api_key="dummy-key", max_retries=0)
    client._client = MagicMock()
    client._client.aio.models.generate_content = AsyncMock(
        return_value=SimpleNamespace(text="not valid json", usage_metadata=None)
    )

    with pytest.raises(AIResponseValidationError):
        await client.generate_structured(
            system_instruction="test",
            user_prompt="hello",
            response_schema=RequirementAgentOutput,
        )


@pytest.mark.anyio
async def test_gemini_client_rate_limit_raises():
    client = GeminiClient(api_key="dummy-key", max_retries=0)
    client._client = MagicMock()
    client._client.aio.models.generate_content = AsyncMock(
        side_effect=genai_errors.APIError(
            429, {"error": {"message": "RESOURCE_EXHAUSTED"}}, None
        )
    )

    with pytest.raises(AIRateLimitError):
        await client.generate_structured(
            system_instruction="test",
            user_prompt="hello",
            response_schema=RequirementAgentOutput,
        )


def test_missing_key_endpoint_returns_503_and_preserves_user_message(
    client, db_session
):
    _, token = make_user(
        db_session, name="NoKey User", email="nokey@example.com", role="user"
    )
    conv_res = client.post(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {token}"},
        json={"title": "Missing key test"},
    )
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["id"]

    app.dependency_overrides[get_orchestrator] = lambda: AIOrchestrator(
        gemini_client=GeminiClient(api_key="")
    )
    try:
        msg_res = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            json={"content": "Dashboard numbers look wrong."},
        )
        assert msg_res.status_code == 503

        history_res = client.get(
            f"/api/v1/conversations/{conv_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert history_res.status_code == 200
        msgs = history_res.json()
        assert len(msgs) == 1
        assert msgs[0]["sender"] == "user"
        assert msgs[0]["content"] == "Dashboard numbers look wrong."
    finally:
        app.dependency_overrides.pop(get_orchestrator, None)
