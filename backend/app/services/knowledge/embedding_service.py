import asyncio
import logging
from google import genai
from google.genai import errors as genai_errors

from app.core.config import settings
from app.services.ai.gemini_client import (
    AIConfigurationError,
    AIProviderError,
    AIRateLimitError,
    AITimeoutError,
)

logger = logging.getLogger(__name__)


class EmbeddingDimensionError(AIProviderError):
    """Raised when returned embedding dimensions are inconsistent or invalid."""


class EmbeddingService:
    """Async Gemini embedding service with dimension validation, retries, and timeouts."""

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
        timeout_seconds: float = 20.0,
        max_retries: int = 2,
    ):
        self.api_key = (api_key if api_key is not None else settings.GEMINI_API_KEY).strip()
        self.model_name = model_name or settings.GEMINI_EMBEDDING_MODEL
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._client = genai.Client(api_key=self.api_key) if self.api_key else None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self._client is not None)

    async def embed_texts(
        self,
        texts: list[str],
        *,
        expected_dim: int | None = None,
    ) -> list[list[float]]:
        if not texts:
            return []
        if not self.is_configured:
            raise AIConfigurationError(
                "GEMINI_API_KEY is not configured for embedding generation."
            )

        for attempt in range(self.max_retries + 1):
            try:
                response = await asyncio.wait_for(
                    self._client.aio.models.embed_content(
                        model=self.model_name,
                        contents=texts,
                    ),
                    timeout=self.timeout_seconds,
                )
                embeddings = [list(e.values) for e in (response.embeddings or [])]
                if len(embeddings) != len(texts):
                    raise EmbeddingDimensionError(
                        f"Expected {len(texts)} embeddings, got {len(embeddings)}"
                    )
                dim = len(embeddings[0])
                if dim == 0:
                    raise EmbeddingDimensionError("Received zero-length embedding vector")
                if expected_dim is not None and dim != expected_dim:
                    raise EmbeddingDimensionError(
                        f"Embedding dimension mismatch: expected {expected_dim}, got {dim}"
                    )
                if any(len(v) != dim for v in embeddings):
                    raise EmbeddingDimensionError("Inconsistent vector dimensions in batch")
                return embeddings

            except asyncio.TimeoutError as exc:
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                raise AITimeoutError("Embedding request timed out") from exc

            except genai_errors.APIError as exc:
                code = getattr(exc, "code", None)
                if code in (401, 403):
                    raise AIConfigurationError("Invalid Gemini API key for embeddings") from exc
                if code == 429:
                    if attempt < self.max_retries:
                        await asyncio.sleep(1.0 * (attempt + 1))
                        continue
                    raise AIRateLimitError("Embedding rate limit exceeded") from exc
                raise AIProviderError(f"Embedding API error: {exc}") from exc

        raise AIProviderError("Embedding generation failed")

    async def embed_query(self, query: str, *, expected_dim: int | None = None) -> list[float]:
        vectors = await self.embed_texts([query], expected_dim=expected_dim)
        return vectors[0]
