"""Application configuration settings for NEXORA."""

from functools import lru_cache
import logging
from typing import List, Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("nexora.config")


class Settings(BaseSettings):
    """Central application settings loaded from environment or defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # App
    APP_NAME: str = "NEXORA"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./nexora.db"

    # AI Provider: "mock" | "bedrock" | "gemini"
    AI_PROVIDER: str = "mock"
    AI_MOCK_DELAY: float = 0.03  # seconds per token in mock streaming

    # Amazon Bedrock
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_DEFAULT_REGION: str = "us-east-1"
    BEDROCK_MODEL_ID: str = "amazon.nova-pro-v1:0"

    # Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL_ID: str = "gemini-2.0-flash-exp"

    # Cloud Provider: "mock" | "aws"
    CLOUD_PROVIDER: str = "mock"

    # Voice Provider: "browser" | "bedrock_nova" | "gemini_live"
    VOICE_PROVIDER: str = "browser"

    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]
    MAX_REQUEST_SIZE: int = 10 * 1024 * 1024  # 10MB
    RATE_LIMIT: str = "60/minute"

    # Logging
    LOG_LEVEL: str = "INFO"

    @model_validator(mode="after")
    def validate_providers(self) -> "Settings":
        """Ensure provider credentials exist or fallback safely to mock."""
        if self.AI_PROVIDER == "bedrock":
            if not self.AWS_ACCESS_KEY_ID or not self.AWS_SECRET_ACCESS_KEY:
                logger.warning(
                    "AWS credentials not configured for Bedrock AI provider. Falling back to mock provider."
                )
                self.AI_PROVIDER = "mock"
        elif self.AI_PROVIDER == "gemini":
            if not self.GEMINI_API_KEY:
                logger.warning(
                    "GEMINI_API_KEY not configured for Gemini AI provider. Falling back to mock provider."
                )
                self.AI_PROVIDER = "mock"

        if self.CLOUD_PROVIDER == "aws":
            if not self.AWS_ACCESS_KEY_ID or not self.AWS_SECRET_ACCESS_KEY:
                logger.warning(
                    "AWS credentials not configured for AWS cloud provider. Falling back to mock provider."
                )
                self.CLOUD_PROVIDER = "mock"

        return self


@lru_cache()
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
