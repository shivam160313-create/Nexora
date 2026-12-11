"""Abstract base interface defining voice input/output provider capabilities in NEXORA."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict


class VoiceProvider(ABC):
    """Abstract interface defining voice assistant streaming and speech capabilities."""

    provider_name: str
    requires_credentials: bool

    @abstractmethod
    async def get_config(self) -> dict[str, Any]:
        """Return frontend configuration parameters for this voice provider."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Verify provider availability and operational readiness."""
        ...

    @abstractmethod
    def get_capabilities(self) -> dict[str, Any]:
        """Return supported features: push_to_talk, continuous, VAD, synthesis, etc."""
        ...
