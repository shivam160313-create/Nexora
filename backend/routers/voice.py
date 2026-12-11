"""Voice router configuring Web Speech recognition, multimodal streaming, and audio transcription."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, File, UploadFile, status

from ..config import get_settings
from ..schemas.voice import (
    VoiceConfigResponse,
    VoiceSessionRequest,
    VoiceSessionResponse,
)
from ..services.voice.factory import (
    get_voice_provider,
    list_available_voice_providers,
)

logger = logging.getLogger("nexora.routers.voice")
router = APIRouter(prefix="/voice", tags=["Voice"])
settings = get_settings()


@router.get("/config", response_model=Dict[str, Any])
async def get_voice_config() -> Dict[str, Any]:
    """Retrieve full configuration and connection parameters for the active voice provider."""
    provider = get_voice_provider()
    return await provider.get_config()


@router.get("/providers", response_model=List[Dict[str, Any]])
async def get_voice_providers() -> List[Dict[str, Any]]:
    """List all supported voice assistant engines, operational statuses, and credentials readiness."""
    return list_available_voice_providers()


@router.post("/transcribe", response_model=Dict[str, Any])
async def transcribe_audio(
    audio_file: Optional[UploadFile] = File(default=None),
) -> Dict[str, Any]:
    """Audio transcription endpoint stub.

    NEXORA is designed for zero-latency in-browser recognition via Web Speech API.
    For server-side transcription, AWS Transcribe or Gemini Live WebSocket streaming is utilized.
    """
    return {
        "status": "client_preferred",
        "transcription": "",
        "message": (
            "NEXORA utilizes native Web Speech API for zero-latency client-side transcription. "
            "Please use the frontend SpeechRecognition interface for real-time speech-to-text."
        ),
        "supported_apis": ["webkitSpeechRecognition", "SpeechRecognition"],
    }


@router.post("/session", response_model=VoiceSessionResponse)
async def create_voice_session(
    payload: VoiceSessionRequest = VoiceSessionRequest(),
) -> VoiceSessionResponse:
    """Initialize a voice interaction session for natural speech commands."""
    provider = get_voice_provider()
    session_id = str(uuid.uuid4())

    prompt_guide = (
        f"Voice session initialized using '{provider.provider_name}' in language '{payload.language}'. "
        f"Speak naturally to inspect, deploy, or remediate cloud infrastructure."
    )

    return VoiceSessionResponse(
        session_id=session_id,
        provider=provider.provider_name,
        status="ready",
        prompt=prompt_guide,
    )
