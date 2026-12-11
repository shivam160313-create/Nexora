"""Abstract base classes and core data models for AI providers in NEXORA."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Optional


@dataclass
class AIMessage:
    """Represents a chat message exchanged with an AI provider."""

    role: str  # "user" | "assistant" | "system"
    content: str

    def to_dict(self) -> dict[str, str]:
        """Convert the message to a dictionary representation."""
        return {
            "role": self.role,
            "content": self.content,
        }


@dataclass
class AIStreamChunk:
    """Represents a streamed fragment from an AI provider response."""

    text: str
    is_final: bool = False
    tool_call: Optional[dict[str, Any]] = None  # e.g. {"name": "...", "arguments": {...}}
    metadata: Optional[dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert the stream chunk to a dictionary representation."""
        data: dict[str, Any] = {
            "text": self.text,
            "is_final": self.is_final,
        }
        if self.tool_call is not None:
            data["tool_call"] = self.tool_call
        if self.metadata:
            data["metadata"] = self.metadata
        return data


class AIProvider(ABC):
    """Abstract interface defining required methods for all NEXORA AI providers."""

    provider_name: str = "base"
    is_mock: bool = False

    @abstractmethod
    async def stream_chat(
        self,
        messages: list[AIMessage],
        system_prompt: str,
        tools: Optional[list[dict[str, Any]]] = None,
        language: str = "en",
    ) -> AsyncIterator[AIStreamChunk]:
        """Stream conversational responses and tool invocation requests.

        Args:
            messages: Conversation message history.
            system_prompt: Contextual instructions and behavioral constraints.
            tools: Optional OpenAI-compatible tool specifications.
            language: Target response language code ('en', 'hi', 'hinglish').

        Yields:
            AIStreamChunk instances as they are generated.
        """
        ...

    @abstractmethod
    async def complete(
        self,
        messages: list[AIMessage],
        system_prompt: str,
        language: str = "en",
    ) -> str:
        """Generate a complete, non-streamed response for messages.

        Args:
            messages: Conversation message history.
            system_prompt: Contextual instructions and behavioral constraints.
            language: Target response language code ('en', 'hi', 'hinglish').

        Returns:
            The complete response string.
        """
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Verify provider connectivity, credentials, and API accessibility.

        Returns:
            True if provider is operational, False otherwise.
        """
        ...
