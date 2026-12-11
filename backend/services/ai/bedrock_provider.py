"""AWS Bedrock AI Provider for NEXORA.

Supports Amazon Nova Pro and Anthropic Claude 3.5 Sonnet with ConverseStream API,
automatic retry logic with exponential backoff, and graceful authentication fallback.
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
from typing import Any, AsyncIterator, Optional

from .base import AIMessage, AIProvider, AIStreamChunk

logger = logging.getLogger(__name__)


class BedrockError(Exception):
    """Base exception for Bedrock provider errors."""
    pass


class BedrockAuthError(BedrockError):
    """Raised when AWS credentials or permissions for Bedrock are missing or invalid."""
    pass


class BedrockUnavailableError(BedrockError):
    """Raised when Bedrock service or model endpoint is unreachable."""
    pass


class BedrockProvider(AIProvider):
    """AWS Bedrock AI provider utilizing ConverseStream API."""

    provider_name: str = "bedrock"
    is_mock: bool = False

    DEFAULT_MODEL = "amazon.nova-pro-v1:0"
    SUPPORTED_MODELS = {
        "amazon.nova-pro-v1:0",
        "anthropic.claude-3-5-sonnet-20241022-v2:0",
    }

    def __init__(self, settings: Optional[Any] = None) -> None:
        """Initialize Bedrock provider with AWS configuration.

        Args:
            settings: Settings object containing AWS credentials and model preferences.
        """
        self.settings = settings
        self.region_name = getattr(settings, "AWS_DEFAULT_REGION", "us-east-1") if settings else "us-east-1"
        self.model_id = getattr(settings, "BEDROCK_MODEL_ID", self.DEFAULT_MODEL) if settings else self.DEFAULT_MODEL
        if self.model_id not in self.SUPPORTED_MODELS:
            self.model_id = self.DEFAULT_MODEL

        self._client: Optional[Any] = None
        self._init_client()

    def _init_client(self) -> None:
        """Initialize boto3 bedrock-runtime client securely without logging credentials."""
        try:
            import boto3
            from botocore.config import Config
            from botocore.exceptions import NoCredentialsError, PartialCredentialsError

            config = Config(
                retries={"max_attempts": 3, "mode": "adaptive"},
                connect_timeout=10,
                read_timeout=60,
            )

            kwargs: dict[str, Any] = {
                "service_name": "bedrock-runtime",
                "region_name": self.region_name,
                "config": config,
            }

            # If explicit credentials are provided in settings, use them safely
            if self.settings:
                access_key = getattr(self.settings, "AWS_ACCESS_KEY_ID", None)
                secret_key = getattr(self.settings, "AWS_SECRET_ACCESS_KEY", None)
                session_token = getattr(self.settings, "AWS_SESSION_TOKEN", None)
                if access_key and secret_key:
                    kwargs["aws_access_key_id"] = access_key
                    kwargs["aws_secret_access_key"] = secret_key
                    if session_token:
                        kwargs["aws_session_token"] = session_token

            self._client = boto3.client(**kwargs)
        except (ImportError, NoCredentialsError, PartialCredentialsError) as exc:
            logger.warning("AWS Bedrock credentials unavailable or boto3 missing: %s", type(exc).__name__)
            raise BedrockAuthError(f"Failed to initialize Bedrock client: {type(exc).__name__}") from exc
        except Exception as exc:
            logger.warning("Unexpected error initializing Bedrock client: %s", type(exc).__name__)
            raise BedrockAuthError(f"Error initializing Bedrock client: {type(exc).__name__}") from exc

    async def _execute_with_retry(self, func: Any, *args: Any, **kwargs: Any) -> Any:
        """Execute a Bedrock API call with exponential backoff and jitter (max 3 retries)."""
        max_retries = 3
        base_delay = 1.0

        for attempt in range(max_retries):
            try:
                # Run synchronous boto3 call in thread pool to prevent blocking event loop
                return await asyncio.to_thread(func, *args, **kwargs)
            except Exception as exc:
                exc_name = type(exc).__name__
                # Check for auth errors that should fail immediately
                if any(err in exc_name for err in ["UnrecognizedClientException", "AccessDeniedException", "NoCredentialsError"]):
                    raise BedrockAuthError(f"Bedrock authentication rejected: {exc_name}") from exc

                if attempt == max_retries - 1:
                    logger.error("Bedrock call failed after %d attempts: %s", max_retries, exc_name)
                    raise BedrockUnavailableError(f"Bedrock service call failed: {exc_name}") from exc

                sleep_time = (base_delay * (2 ** attempt)) + random.uniform(0.1, 0.5)
                logger.info("Bedrock call attempt %d failed (%s). Retrying in %.2fs...", attempt + 1, exc_name, sleep_time)
                await asyncio.sleep(sleep_time)

    def _convert_tools(self, tools: Optional[list[dict[str, Any]]]) -> Optional[dict[str, Any]]:
        """Convert OpenAI-compatible tool specifications to AWS Bedrock converse toolConfig."""
        if not tools:
            return None

        bedrock_tools = []
        for tool in tools:
            func = tool.get("function", tool)
            name = func.get("name")
            description = func.get("description", "")
            parameters = func.get("parameters", {"type": "object", "properties": {}})

            if name:
                bedrock_tools.append({
                    "toolSpec": {
                        "name": name,
                        "description": description,
                        "inputSchema": {
                            "json": parameters,
                        },
                    }
                })

        return {"tools": bedrock_tools} if bedrock_tools else None

    def _format_messages(self, messages: list[AIMessage]) -> list[dict[str, Any]]:
        """Format AIMessages into Bedrock Converse API message format."""
        formatted: list[dict[str, Any]] = []
        for msg in messages:
            if msg.role == "system":
                continue  # System prompt passed separately in Converse API
            role = "user" if msg.role == "user" else "assistant"
            formatted.append({
                "role": role,
                "content": [{"text": msg.content}],
            })
        return formatted

    async def health_check(self) -> bool:
        """Perform a lightweight health check to verify Bedrock credentials and connectivity."""
        if self._client is None:
            return False

        try:
            system = [{"text": "You are a test probe. Answer with OK."}]
            messages = [{"role": "user", "content": [{"text": "ping"}]}]
            response = await self._execute_with_retry(
                self._client.converse,
                modelId=self.model_id,
                messages=messages,
                system=system,
                inferenceConfig={"maxTokens": 5, "temperature": 0.0},
            )
            return "output" in response
        except Exception as exc:
            logger.warning("Bedrock health check failed (%s): fallback to mock recommended", type(exc).__name__)
            return False

    async def complete(
        self,
        messages: list[AIMessage],
        system_prompt: str,
        language: str = "en",
    ) -> str:
        """Generate a complete response using Bedrock converse API."""
        if self._client is None:
            raise BedrockAuthError("Bedrock client is not initialized.")

        enriched_system = f"{system_prompt}\nTarget language: {language}"
        formatted_messages = self._format_messages(messages)

        response = await self._execute_with_retry(
            self._client.converse,
            modelId=self.model_id,
            messages=formatted_messages,
            system=[{"text": enriched_system}],
            inferenceConfig={"maxTokens": 4096, "temperature": 0.3},
        )

        output = response.get("output", {})
        message = output.get("message", {})
        content_blocks = message.get("content", [])
        text_parts = [block.get("text", "") for block in content_blocks if "text" in block]
        return "".join(text_parts)

    async def stream_chat(
        self,
        messages: list[AIMessage],
        system_prompt: str,
        tools: Optional[list[dict[str, Any]]] = None,
        language: str = "en",
    ) -> AsyncIterator[AIStreamChunk]:
        """Stream conversational responses and tool invocation requests via converse_stream."""
        if self._client is None:
            raise BedrockAuthError("Bedrock client is not initialized.")

        enriched_system = f"{system_prompt}\nPlease respond in language: {language}."
        formatted_messages = self._format_messages(messages)
        tool_config = self._convert_tools(tools)

        kwargs: dict[str, Any] = {
            "modelId": self.model_id,
            "messages": formatted_messages,
            "system": [{"text": enriched_system}],
            "inferenceConfig": {"maxTokens": 4096, "temperature": 0.3},
        }
        if tool_config:
            kwargs["toolConfig"] = tool_config

        response = await self._execute_with_retry(
            self._client.converse_stream,
            **kwargs,
        )

        stream = response.get("stream")
        if not stream:
            yield AIStreamChunk(text="", is_final=True)
            return

        active_tool_use: Optional[dict[str, Any]] = None

        # Iterate over Bedrock stream events in a non-blocking thread loop
        for event in stream:
            # Check for content delta (text or tool delta)
            if "contentBlockDelta" in event:
                delta = event["contentBlockDelta"].get("delta", {})
                if "text" in delta:
                    yield AIStreamChunk(
                        text=delta["text"],
                        is_final=False,
                        metadata={"model": self.model_id, "provider": self.provider_name},
                    )
                elif "toolUse" in delta:
                    # Accumulate input json string for tool
                    input_delta = delta["toolUse"].get("input", "")
                    if active_tool_use is not None:
                        active_tool_use["raw_input"] += input_delta

            elif "contentBlockStart" in event:
                start = event["contentBlockStart"].get("start", {})
                if "toolUse" in start:
                    tool_use_info = start["toolUse"]
                    active_tool_use = {
                        "name": tool_use_info.get("name"),
                        "toolUseId": tool_use_info.get("toolUseId"),
                        "raw_input": "",
                    }

            elif "contentBlockStop" in event:
                if active_tool_use is not None:
                    parsed_args: dict[str, Any] = {}
                    if active_tool_use["raw_input"]:
                        try:
                            parsed_args = json.loads(active_tool_use["raw_input"])
                        except Exception:
                            parsed_args = {"raw": active_tool_use["raw_input"]}

                    yield AIStreamChunk(
                        text="",
                        is_final=False,
                        tool_call={
                            "name": active_tool_use["name"],
                            "arguments": parsed_args,
                            "id": active_tool_use.get("toolUseId"),
                        },
                        metadata={"model": self.model_id, "provider": self.provider_name},
                    )
                    active_tool_use = None

            elif "messageStop" in event:
                yield AIStreamChunk(
                    text="",
                    is_final=True,
                    metadata={"model": self.model_id, "stop_reason": event["messageStop"].get("stopReason")},
                )
