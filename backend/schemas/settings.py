"""Schemas for runtime application configuration and user preferences."""

from typing import List, Optional

from pydantic import BaseModel, Field


class SettingsConfigResponse(BaseModel):
    """Non-secret configuration returned to the frontend."""

    app_name: str
    app_version: str
    ai_provider: str
    cloud_provider: str
    voice_provider: str
    debug: bool
    cors_origins: List[str]
    rate_limit: str
    supported_languages: List[str] = Field(
        default_factory=lambda: ["en", "hi", "hinglish"]
    )
    current_language: str = "en"
    theme: str = "dark"
    aws_region: str = "us-east-1"
    is_mock_mode: bool = True


class SettingsUpdateRequest(BaseModel):
    """Update runtime user preferences stored in the database."""

    language: Optional[str] = Field(default=None, max_length=10)
    theme: Optional[str] = Field(default=None, max_length=20)
