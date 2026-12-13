import logging
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]
logger = logging.getLogger(__name__)

WEAK_SECRET_MARKERS = {
    "",
    "your-secret-key",
    "changeme",
    "secret",
    "replace_with_a_long_random_secret",
}


class Settings(BaseSettings):
    APP_NAME: str = "ResolveAI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    DATABASE_URL: str
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    RESET_TOKEN_EXPIRE_MINUTES: int = 15
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: str = "http://localhost:5173"
    AUTH_RATE_LIMIT_MAX_REQUESTS: int = 20
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@resolveai.local"

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [
            origin.strip().rstrip("/")
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]
        if not origins and self.FRONTEND_URL:
            origins = [self.FRONTEND_URL.strip().rstrip("/")]
        return origins

    def validate_runtime_security(self) -> None:
        env = self.APP_ENV.strip().lower()
        secret = (self.SECRET_KEY or "").strip()
        is_weak_secret = len(secret) < 32 or secret.lower() in WEAK_SECRET_MARKERS

        if env == "production":
            if self.DEBUG:
                raise RuntimeError(
                    "Production startup blocked: DEBUG must be false when APP_ENV=production."
                )
            if is_weak_secret:
                raise RuntimeError(
                    "Production startup blocked: SECRET_KEY must be at least 32 characters and non-default."
                )
        elif is_weak_secret:
            logger.warning(
                "SECRET_KEY is short or using a development placeholder; configure a >=32-char random secret before deployment."
            )


settings = Settings()
