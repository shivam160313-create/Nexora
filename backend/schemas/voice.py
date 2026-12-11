"""Schemas for voice synthesis, transcription, and interactive streaming."""

from typing import List, Optional

from pydantic import BaseModel, Field


class VoiceConfigResponse(BaseModel):
    """Voice assistant capabilities and active provider configuration."""

    provider: str
    supported_languages: List[str]
    sample_rate: int = 16000
    is_active: bool = True


class VoiceSessionRequest(BaseModel):
    """Payload to initiate a new bidirectional voice session."""

    language: str = Field(default="en", max_length=10)
    voice_id: Optional[str] = None


class VoiceSessionResponse(BaseModel):
    """Voice session metadata and connection configuration."""

    session_id: str
    provider: str
    status: str
    prompt: str
