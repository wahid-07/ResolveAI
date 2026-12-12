import asyncio
import json
import logging
import time
from dataclasses import dataclass
from typing import TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.core.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class AIServiceError(Exception):
    """Base exception for AI service failures."""


class AIConfigurationError(AIServiceError):
    """Raised when GEMINI_API_KEY is missing or invalid."""


class AIRateLimitError(AIServiceError):
    """Raised when Gemini API rate limit is exceeded."""


class AITimeoutError(AIServiceError):
    """Raised when Gemini API call times out."""


class AIResponseValidationError(AIServiceError):
    """Raised when model output fails JSON or Pydantic validation."""


class AIProviderError(AIServiceError):
    """Raised on unexpected Gemini provider/network failures."""


@dataclass
class GeminiCallResult:
    parsed: BaseModel
    model_name: str
    latency_ms: int
    token_usage: dict[str, int]


class GeminiClient:
    """Async-friendly wrapper around google-genai with retries, timeouts, and Pydantic validation."""

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
        timeout_seconds: float = 25.0,
        max_retries: int = 2,
    ):
        self.api_key = (api_key if api_key is not None else settings.GEMINI_API_KEY).strip()
        self.model_name = model_name or settings.GEMINI_MODEL
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._client = genai.Client(api_key=self.api_key) if self.api_key else None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self._client is not None)

    def _extract_token_usage(self, response) -> dict[str, int]:
        meta = getattr(response, "usage_metadata", None)
        if meta is None:
            return {}
        usage = {}
        for field in (
            "prompt_token_count",
            "candidates_token_count",
            "total_token_count",
        ):
            val = getattr(meta, field, None)
            if isinstance(val, int):
                usage[field] = val
        return usage

    async def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        response_schema: type[T],
        temperature: float = 0.2,
    ) -> GeminiCallResult:
        if not self.is_configured:
            raise AIConfigurationError(
                "GEMINI_API_KEY is not configured. Add a valid key to .env to enable AI responses."
            )

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            response_mime_type="application/json",
            response_schema=response_schema,
        )

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            start = time.perf_counter()
            try:
                response = await asyncio.wait_for(
                    self._client.aio.models.generate_content(
                        model=self.model_name,
                        contents=user_prompt,
                        config=config,
                    ),
                    timeout=self.timeout_seconds,
                )
                latency_ms = int((time.perf_counter() - start) * 1000)

                raw_text = (getattr(response, "text", None) or "").strip()
                if not raw_text:
                    raise AIResponseValidationError("Gemini returned an empty response")

                data = json.loads(raw_text)
                parsed = response_schema.model_validate(data)
                token_usage = self._extract_token_usage(response)

                logger.info(
                    "Gemini call succeeded model=%s latency_ms=%d tokens=%s",
                    self.model_name,
                    latency_ms,
                    token_usage.get("total_token_count", "unknown"),
                )
                return GeminiCallResult(
                    parsed=parsed,
                    model_name=self.model_name,
                    latency_ms=latency_ms,
                    token_usage=token_usage,
                )

            except asyncio.TimeoutError as exc:
                last_error = AITimeoutError(
                    f"Gemini request timed out after {self.timeout_seconds}s"
                )
                logger.warning("Gemini timeout attempt=%d", attempt + 1)
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                raise last_error from exc

            except (json.JSONDecodeError, ValidationError, AIResponseValidationError) as exc:
                last_error = AIResponseValidationError(
                    f"Invalid structured AI response: {exc}"
                )
                logger.warning("Gemini validation error attempt=%d: %s", attempt + 1, exc)
                if attempt < self.max_retries:
                    await asyncio.sleep(0.3)
                    continue
                raise last_error from exc

            except genai_errors.APIError as exc:
                code = getattr(exc, "code", None)
                msg = str(exc)
                if code in (401, 403) or "API_KEY_INVALID" in msg:
                    raise AIConfigurationError("Gemini API key is invalid or unauthorized") from exc
                if code == 429 or "RESOURCE_EXHAUSTED" in msg:
                    last_error = AIRateLimitError("Gemini API rate limit exceeded. Please retry shortly.")
                    if attempt < self.max_retries:
                        await asyncio.sleep(1.0 * (attempt + 1))
                        continue
                    raise last_error from exc
                last_error = AIProviderError(f"Gemini API error: {msg}")
                if attempt < self.max_retries and (code is None or code >= 500):
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                raise last_error from exc

            except Exception as exc:
                last_error = AIProviderError(f"Unexpected Gemini client error: {exc}")
                logger.exception("Unexpected error during Gemini call")
                raise last_error from exc

        raise last_error or AIProviderError("Gemini request failed")
