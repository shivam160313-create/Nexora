"""Google Gemini AI Provider for NEXORA.

Supports gemini-2.0-flash-exp with streaming generation, function calling,
graceful authentication fallback, and exponential backoff retry logic.
"""

from __future__ import annotations

import asyncio
import logging
import os
import random
from typing import Any, AsyncIterator, Optional

from .base import AIMessage, AIProvider, AIStreamChunk

logger = logging.getLogger(__name__)


class GeminiError(Exception):
    """Base exception for Google Gemini provider errors."""
    pass


class GeminiAuthError(GeminiError):
    """Raised when Google Gemini API key is missing, invalid, or unauthorized."""
    pass


class GeminiUnavailableError(GeminiError):
    """Raised when Google Gemini service is unreachable or encounters rate limits."""
    pass


class GeminiProvider(AIProvider):
    """Google Gemini AI provider utilizing google.generativeai SDK."""

    provider_name: str = "gemini"
    is_mock: bool = False

    DEFAULT_MODEL = "gemini-2.0-flash-exp"

    def __init__(self, settings: Optional[Any] = None) -> None:
        """Initialize Google Gemini provider securely.

        Args:
            settings: Settings object containing GEMINI_API_KEY and model preference.
        """
        self.settings = settings
        self.model_name = getattr(settings, "GEMINI_MODEL", self.DEFAULT_MODEL) if settings else self.DEFAULT_MODEL
        self.api_key: Optional[str] = None
        self._genai: Optional[Any] = None
        self._init_client()

    def _init_client(self) -> None:
        """Initialize google.generativeai SDK without logging API key."""
        # Retrieve API key from settings or environment
        if self.settings and hasattr(self.settings, "GEMINI_API_KEY"):
            self.api_key = getattr(self.settings, "GEMINI_API_KEY")
        if not self.api_key:
            self.api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

        if not self.api_key:
            logger.warning("Google Gemini API key not found in settings or environment")
            raise GeminiAuthError("GEMINI_API_KEY is not set.")

        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self._genai = genai
        except ImportError as exc:
            logger.warning("google.generativeai SDK is not installed")
            raise GeminiUnavailableError("google-generativeai package is not installed") from exc
        except Exception as exc:
            logger.warning("Failed to configure Gemini client: %s", type(exc).__name__)
            raise GeminiAuthError(f"Gemini configuration error: {type(exc).__name__}") from exc

    async def _execute_with_retry(self, func: Any, *args: Any, **kwargs: Any) -> Any:
        """Execute a Gemini API call with exponential backoff (max 3 retries)."""
        max_retries = 3
        base_delay = 1.0

        for attempt in range(max_retries):
            try:
                if asyncio.iscoroutinefunction(func):
                    return await func(*args, **kwargs)
                return await asyncio.to_thread(func, *args, **kwargs)
            except Exception as exc:
                exc_str = str(exc).lower()
                # Check for explicit auth errors
                if any(k in exc_str for k in ["api key", "unauthorized", "permissiondenied", "invalid api key"]):
                    raise GeminiAuthError("Gemini API key is invalid or rejected.") from exc

                if attempt == max_retries - 1:
                    logger.error("Gemini call failed after %d retries: %s", max_retries, type(exc).__name__)
                    raise GeminiUnavailableError(f"Gemini call failed: {type(exc).__name__}") from exc

                sleep_time = (base_delay * (2 ** attempt)) + random.uniform(0.1, 0.5)
                logger.info("Gemini call attempt %d failed (%s). Retrying in %.2fs...", attempt + 1, type(exc).__name__, sleep_time)
                await asyncio.sleep(sleep_time)

    def _convert_tools(self, tools: Optional[list[dict[str, Any]]]) -> Optional[list[Any]]:
        """Convert OpenAI-compatible tool specifications to Gemini function declarations."""
        if not tools:
            return None

        declarations = []
        for tool in tools:
            func = tool.get("function", tool)
            name = func.get("name")
            description = func.get("description", "")
            parameters = func.get("parameters", {"type": "object", "properties": {}})

            if name:
                declarations.append({
                    "name": name,
                    "description": description,
                    "parameters": parameters,
                })

        return declarations if declarations else None

    def _format_contents(self, messages: list[AIMessage]) -> list[dict[str, Any]]:
        """Format AIMessages into Gemini conversation history contents."""
        contents: list[dict[str, Any]] = []
        for msg in messages:
            if msg.role == "system":
                continue
            role = "user" if msg.role == "user" else "model"
            contents.append({
                "role": role,
                "parts": [msg.content],
            })
        return contents

    async def health_check(self) -> bool:
        """Verify API key validity and model accessibility with a lightweight query."""
        if not self._genai:
            return False

        try:
            model = self._genai.GenerativeModel(
                model_name=self.model_name,
                generation_config={"max_output_tokens": 5, "temperature": 0.0},
            )
            response = await self._execute_with_retry(
                model.generate_content_async,
                "ping",
            )
            return bool(response and response.text)
        except Exception as exc:
            logger.warning("Gemini health check failed (%s): fallback to mock recommended", type(exc).__name__)
            return False

    async def complete(
        self,
        messages: list[AIMessage],
        system_prompt: str,
        language: str = "en",
    ) -> str:
        """Generate a complete response using Gemini generate_content."""
        if not self._genai:
            raise GeminiAuthError("Gemini client is not initialized.")

        enriched_system = f"{system_prompt}\nTarget language: {language}."
        contents = self._format_contents(messages)

        model = self._genai.GenerativeModel(
            model_name=self.model_name,
            system_instruction=enriched_system,
            generation_config={"max_output_tokens": 4096, "temperature": 0.3},
        )

        response = await self._execute_with_retry(
            model.generate_content_async,
            contents,
        )
        return response.text if response and hasattr(response, "text") else ""

    async def stream_chat(
        self,
        messages: list[AIMessage],
        system_prompt: str,
        tools: Optional[list[dict[str, Any]]] = None,
        language: str = "en",
    ) -> AsyncIterator[AIStreamChunk]:
        """Stream conversational responses and map Gemini function calls to AIStreamChunks."""
        if not self._genai:
            raise GeminiAuthError("Gemini client is not initialized.")

        enriched_system = f"{system_prompt}\nPlease reply in language: {language}."
        contents = self._format_contents(messages)
        gemini_tools = self._convert_tools(tools)

        model_kwargs: dict[str, Any] = {
            "model_name": self.model_name,
            "system_instruction": enriched_system,
            "generation_config": {"max_output_tokens": 4096, "temperature": 0.3},
        }
        if gemini_tools:
            model_kwargs["tools"] = gemini_tools

        model = self._genai.GenerativeModel(**model_kwargs)

        response_stream = await self._execute_with_retry(
            model.generate_content_async,
            contents,
            stream=True,
        )

        async for chunk in response_stream:
            # Check for candidate parts
            if chunk.candidates:
                for candidate in chunk.candidates:
                    if candidate.content and candidate.content.parts:
                        for part in candidate.content.parts:
                            # Handle tool / function calls
                            if hasattr(part, "function_call") and part.function_call:
                                fn = part.function_call
                                args_dict: dict[str, Any] = {}
                                if hasattr(fn, "args"):
                                    try:
                                        args_dict = dict(fn.args)
                                    except Exception:
                                        args_dict = {}

                                yield AIStreamChunk(
                                    text="",
                                    is_final=False,
                                    tool_call={
                                        "name": getattr(fn, "name", ""),
                                        "arguments": args_dict,
                                    },
                                    metadata={"model": self.model_name, "provider": self.provider_name},
                                )

                            # Handle textual chunks
                            elif hasattr(part, "text") and part.text:
                                yield AIStreamChunk(
                                    text=part.text,
                                    is_final=False,
                                    metadata={"model": self.model_name, "provider": self.provider_name},
                                )

        # Emit final chunk
        yield AIStreamChunk(text="", is_final=True)
