"""Provider factory for NEXORA AI services.

Selects and instantiates the configured AI provider (Bedrock, Gemini, or Mock),
verifies health, and caches the operational provider as a module-level singleton.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Optional

from .base import AIProvider
from .bedrock_provider import BedrockProvider
from .gemini_provider import GeminiProvider
from .mock_provider import MockAIProvider

logger = logging.getLogger(__name__)

# Module-level singleton cache
_cached_provider: Optional[AIProvider] = None


def reset_provider() -> None:
    """Clear cached provider singleton (used for tests and runtime configuration reloads)."""
    global _cached_provider
    _cached_provider = None


async def get_ai_provider(settings: Optional[Any] = None) -> AIProvider:
    """Resolve and return an operational AIProvider singleton.

    Attempts to instantiate and health-check the provider requested by settings.AI_PROVIDER.
    If the requested provider fails authentication, health checks, or is unreachable,
    it gracefully logs a warning and falls back to MockAIProvider.

    Args:
        settings: Optional configuration settings object.

    Returns:
        An initialized AIProvider instance.
    """
    global _cached_provider
    if _cached_provider is not None:
        return _cached_provider

    provider_type = "mock"
    if settings is not None and hasattr(settings, "AI_PROVIDER"):
        provider_type = str(settings.AI_PROVIDER).lower()
    else:
        provider_type = os.getenv("AI_PROVIDER", "mock").lower()

    if provider_type == "bedrock":
        try:
            provider = BedrockProvider(settings)
            if await provider.health_check():
                logger.info("Successfully connected to AWS Bedrock provider (%s)", provider.model_id)
                _cached_provider = provider
                return provider
            else:
                logger.warning("AWS Bedrock health check failed; falling back to Mock AI Provider")
        except Exception as e:
            logger.warning("Bedrock unavailable, falling back to mock: %s", type(e).__name__)

    elif provider_type == "gemini":
        try:
            provider = GeminiProvider(settings)
            if await provider.health_check():
                logger.info("Successfully connected to Google Gemini provider (%s)", provider.model_name)
                _cached_provider = provider
                return provider
            else:
                logger.warning("Google Gemini health check failed; falling back to Mock AI Provider")
        except Exception as e:
            logger.warning("Gemini unavailable, falling back to mock: %s", type(e).__name__)

    logger.info("Using MockAIProvider as active AI engine")
    mock_provider = MockAIProvider(settings)
    _cached_provider = mock_provider
    return mock_provider
