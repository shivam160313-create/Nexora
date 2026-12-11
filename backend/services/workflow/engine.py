"""Workflow Engine for NEXORA.

Orchestrates multi-turn conversation flow, intent classification,
tool invocation pipelines, risk-gated approvals, and audit logging.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Optional

from ..ai.base import AIMessage, AIProvider, AIStreamChunk
from ..tools.registry import (
    RiskLevel,
    ToolCall,
    ToolRegistry,
    ToolResult,
    create_tool_call,
    create_tool_result,
    extract_parameters,
    is_high_risk,
)
from .intent_classifier import IntentClassifier

logger = logging.getLogger(__name__)


@dataclass
class StreamChunk:
    """Standardized output chunk yielded across SSE and WebSocket streams."""

    type: str  # "text" | "tool_start" | "tool_result" | "plan" | "done" | "error"
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert chunk to a JSON-serializable dictionary."""
        return {
            "type": self.type,
            "content": self.content,
            "metadata": self.metadata,
        }


@dataclass
class PendingApproval:
    """Represents a paused HIGH/CRITICAL action awaiting human authorization."""

    approval_token: str
    conversation_id: str
    tool_call: ToolCall
    risk_level: Any
    description: str
    created_at: str
    status: str = "pending"  # "pending" | "approved" | "rejected" | "expired"


class WorkflowEngine:
    """Coordinates intent classification, AI inference, and gated tool execution."""

    def __init__(self, ai_provider: AIProvider, tool_registry: ToolRegistry) -> None:
        """Initialize workflow engine.

        Args:
            ai_provider: Operational AI provider instance.
            tool_registry: Central tool registry.
        """
        self.ai_provider = ai_provider
        self.tool_registry = tool_registry
        self.intent_classifier = IntentClassifier()

        # In-memory storage for pending approvals and audit trails
        self._pending_approvals: dict[str, PendingApproval] = {}
        self._audit_logs: list[dict[str, Any]] = []

    def _build_system_prompt(self, language: str = "en") -> str:
        """Construct the system prompt detailing NEXORA persona, safety, and tools."""
        lang_instructions = {
            "en": "Respond in clear, professional English with Markdown formatting.",
            "hi": "स्पष्ट और तकनीकी रूप से सटीक हिंदी (Devanagari) में उत्तर दें।",
            "hinglish": "Respond in natural Hinglish (conversational Hindi transliterated into Latin script).",
        }
        lang_guide = lang_instructions.get(language.lower(), lang_instructions["en"])

        prompt = (
            "You are NEXORA, a production-grade AI Cloud Infrastructure Assistant.\n"
            "You help DevOps, SRE, and cloud engineers inspect, deploy, manage, and optimize AWS resources.\n\n"
            "Guiding Principles:\n"
            "1. Zero-Touch Safety: High-risk operations (launching servers, stopping services) and Critical-risk operations "
            "(deleting S3 buckets, destroying databases) require explicit human confirmation.\n"
            "2. Never expose AWS secret keys, access tokens, or private credentials in output.\n"
            "3. Strive for concise tables, code blocks, and actionable steps.\n\n"
            f"Language Directive: {lang_guide}\n"
        )
        return prompt

    async def _log_audit(
        self,
        event_type: str,
        conversation_id: str,
        details: dict[str, Any],
    ) -> None:
        """Append an audit record to the persistent audit log."""
        record = {
            "id": uuid.uuid4().hex,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "conversation_id": conversation_id,
            "details": details,
        }
        self._audit_logs.append(record)
        logger.info(
            "AUDIT [%s] conv=%s: %s",
            event_type,
            conversation_id,
            details.get("tool_name", details.get("action", "unknown")),
        )

    async def process_message(
        self,
        conversation_id: str,
        user_message: str,
        conversation_history: list[AIMessage],
        language: str = "en",
    ) -> AsyncIterator[StreamChunk]:
        """Stream conversational chunks, handle tool calls, and yield approval plans.

        Workflow Steps:
            1. Fast intent classification.
            2. Build system prompt.
            3. Call AI provider stream_chat with registered tool definitions.
            4. If AI requests a tool call:
               - Check risk level.
               - If LOW / MEDIUM: execute immediately, yield result, inject follow-up.
               - If HIGH / CRITICAL: yield a "plan" chunk with an approval token and halt.
            5. Stream text chunks to client.
            6. Emit done chunk and log audit.
        """
        # 1. Intent classification
        intent = self.intent_classifier.classify(user_message, language=language)
        logger.debug("Conversation %s message intent: %s", conversation_id, intent)

        # 2. Build system prompt and prepare tools
        system_prompt = self._build_system_prompt(language)
        tools = self.tool_registry.get_tools_for_llm()

        messages = list(conversation_history)
        if not messages or messages[-1].content != user_message:
            messages.append(AIMessage(role="user", content=user_message))

        # 3. Stream AI response
        tool_call_to_process: Optional[dict[str, Any]] = None
        has_yielded_plan = False

        try:
            async for chunk in self.ai_provider.stream_chat(
                messages=messages,
                system_prompt=system_prompt,
                tools=tools,
                language=language,
            ):
                # Check for tool call requested by AI provider
                if chunk.tool_call:
                    tool_call_to_process = chunk.tool_call
                    tool_name = tool_call_to_process.get("name", "")
                    arguments = tool_call_to_process.get("arguments", {})

                    tool_def = self.tool_registry.get_tool(tool_name)
                    risk_level = tool_def.risk_level if tool_def else RiskLevel.LOW
                    risk_str = getattr(risk_level, "value", str(risk_level)).upper()

                    # Notify client tool execution is starting or planned
                    yield StreamChunk(
                        type="tool_start",
                        content=f"Preparing tool '{tool_name}' (Risk: {risk_str})...",
                        metadata={"tool_name": tool_name, "risk_level": risk_str, "arguments": arguments},
                    )

                    # Assess risk level: HIGH or CRITICAL requires human approval
                    if is_high_risk(risk_level):
                        approval_token = uuid.uuid4().hex
                        call_obj = create_tool_call(tool_name=tool_name, parameters=arguments)
                        pending = PendingApproval(
                            approval_token=approval_token,
                            conversation_id=conversation_id,
                            tool_call=call_obj,
                            risk_level=risk_level,
                            description=tool_def.description if tool_def else "",
                            created_at=datetime.now(timezone.utc).isoformat(),
                        )
                        self._pending_approvals[approval_token] = pending

                        await self._log_audit(
                            event_type="APPROVAL_REQUESTED",
                            conversation_id=conversation_id,
                            details={
                                "approval_token": approval_token,
                                "tool_name": tool_name,
                                "risk_level": risk_str,
                                "parameters": arguments,
                            },
                        )

                        # Yield approval plan chunk
                        yield StreamChunk(
                            type="plan",
                            content=(
                                f"⚠️ Action '{tool_name}' has {risk_str} risk level. "
                                f"Human approval required to execute."
                            ),
                            metadata={
                                "approval_token": approval_token,
                                "tool_name": tool_name,
                                "risk_level": risk_str,
                                "parameters": arguments,
                                "description": pending.description,
                            },
                        )
                        has_yielded_plan = True
                        break  # Stop streaming until user approves

                    else:
                        # LOW or MEDIUM: Execute immediately
                        call_obj = create_tool_call(tool_name=tool_name, parameters=arguments)
                        tool_result = await self.tool_registry.execute(call_obj, skip_approval_check=False)

                        await self._log_audit(
                            event_type="TOOL_EXECUTED",
                            conversation_id=conversation_id,
                            details={
                                "tool_name": tool_name,
                                "success": tool_result.success,
                                "error": tool_result.error,
                            },
                        )

                        res_payload = getattr(tool_result, "result", getattr(tool_result, "data", None))
                        yield StreamChunk(
                            type="tool_result",
                            content="Tool executed successfully." if tool_result.success else f"Tool failed: {tool_result.error}",
                            metadata={
                                "tool_name": tool_name,
                                "success": tool_result.success,
                                "data": res_payload,
                                "result": res_payload,
                                "error": tool_result.error,
                            },
                        )

                # Stream standard textual chunks
                if chunk.text:
                    yield StreamChunk(
                        type="text",
                        content=chunk.text,
                        metadata=chunk.metadata or {},
                    )

            if not has_yielded_plan:
                yield StreamChunk(
                    type="done",
                    content="",
                    metadata={"intent": intent, "conversation_id": conversation_id},
                )

        except Exception as exc:
            logger.error("Error during workflow processing: %s", exc, exc_info=True)
            yield StreamChunk(
                type="error",
                content=f"An error occurred while processing message: {str(exc)}",
                metadata={"error_type": type(exc).__name__},
            )

    async def execute_approved_action(
        self,
        approval_token: str,
        approved: bool,
    ) -> ToolResult:
        """Execute a previously held HIGH/CRITICAL-risk action upon user confirmation.

        Args:
            approval_token: Unique token generated during the plan phase.
            approved: True to execute, False to reject and abort.

        Returns:
            ToolResult containing execution result or rejection notice.
        """
        pending = self._pending_approvals.get(approval_token)
        if not pending:
            return create_tool_result(
                tool_name="unknown",
                success=False,
                error="Invalid, expired, or non-existent approval token.",
                requires_approval=False,
            )

        if pending.status != "pending":
            return create_tool_result(
                tool_name=pending.tool_call.tool_name,
                success=False,
                error=f"Action is already marked as {pending.status}.",
                requires_approval=False,
            )

        if not approved:
            pending.status = "rejected"
            await self._log_audit(
                event_type="ACTION_REJECTED",
                conversation_id=pending.conversation_id,
                details={
                    "approval_token": approval_token,
                    "tool_name": pending.tool_call.tool_name,
                },
            )
            return create_tool_result(
                tool_name=pending.tool_call.tool_name,
                success=False,
                error="User rejected execution of this action.",
                requires_approval=False,
            )

        # Approved: execute with skip_approval_check=True
        pending.status = "approved"
        logger.info("Executing approved action '%s' (token: %s)", pending.tool_call.tool_name, approval_token)

        result = await self.tool_registry.execute(
            pending.tool_call,
            skip_approval_check=True,
        )

        await self._log_audit(
            event_type="APPROVED_ACTION_EXECUTED",
            conversation_id=pending.conversation_id,
            details={
                "approval_token": approval_token,
                "tool_name": pending.tool_call.tool_name,
                "success": result.success,
                "error": result.error,
            },
        )

        return result
