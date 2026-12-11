"""Factory for resolving and instantiating voice providers."""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

from ...config import get_settings
from .base import VoiceProvider
from .bedrock_nova import BedrockNovaVoiceProvider
from .browser_fallback import BrowserVoiceProvider
from .gemini_live import GeminiLiveVoiceProvider

logger = logging.getLogger("nexora.voice.factory")


def get_voice_provider(provider_type: Optional[str] = None) -> VoiceProvider:
    """Resolve and return an operational VoiceProvider instance.

    Defaults securely to BrowserVoiceProvider which requires zero API keys and works
    in all standard modern browsers.
    """
    settings = get_settings()
    selected = (
        provider_type
        or settings.VOICE_PROVIDER
        or os.getenv("VOICE_PROVIDER", "browser")
    ).lower()

    if selected == "bedrock_nova":
        provider = BedrockNovaVoiceProvider()
        access_key = settings.AWS_ACCESS_KEY_ID or os.getenv("AWS_ACCESS_KEY_ID")
        if access_key:
            return provider
        logger.info("Bedrock Nova credentials missing; defaulting to BrowserVoiceProvider")

    elif selected == "gemini_live":
        provider = GeminiLiveVoiceProvider()
        api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
        if api_key:
            return provider
        logger.info("Gemini Live credentials missing; defaulting to BrowserVoiceProvider")

    return BrowserVoiceProvider()


def list_available_voice_providers() -> list[dict[str, Any]]:
    """List all supported voice providers, their capability summaries, and availability."""
    settings = get_settings()
    has_aws = bool(settings.AWS_ACCESS_KEY_ID or os.getenv("AWS_ACCESS_KEY_ID"))
    has_gemini = bool(settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY"))

    return [
        {
            "id": "browser",
            "name": "Browser Web Speech API",
            "type": "client_native",
            "requires_credentials": False,
            "is_available": True,
            "description": "Native speech recognition and neural synthesis inside the user's browser.",
            "is_default": True,
        },
        {
            "id": "bedrock_nova",
            "name": "Amazon Nova Sonic",
            "type": "cloud_duplex",
            "requires_credentials": True,
            "is_available": has_aws,
            "description": "Ultra-low latency bidirectional audio streaming with live interruption.",
            "is_default": False,
        },
        {
            "id": "gemini_live",
            "name": "Google Gemini 2.0 Live",
            "type": "cloud_duplex",
            "requires_credentials": True,
            "is_available": has_gemini,
            "description": "Multimodal conversational duplex streaming via Gemini Live WebSocket API.",
            "is_default": False,
        },
    ]
