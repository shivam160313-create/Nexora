"""NEXORA Tool Registry and Execution Engine.

Enforces tool allowlisting, schema validation, risk-level approval checks,
and execution timeouts. Fully compatible with backend.schemas.tool.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import uuid
from enum import Enum
from typing import Any, Callable, Optional

# Attempt import from backend.schemas.tool, or provide standard fallback
try:
    from backend.schemas.tool import RiskLevel, ToolCall, ToolDefinition, ToolResult
except ImportError:
    from pydantic import BaseModel, Field

    class RiskLevel(str, Enum):
        LOW = "low"
        MEDIUM = "medium"
        HIGH = "high"
        CRITICAL = "critical"

    class ToolDefinition(BaseModel):
        name: str
        description: str
        input_schema: dict[str, Any] = Field(default_factory=lambda: {"type": "object", "properties": {}})
        permission_requirements: list[str] = Field(default_factory=list)
        risk_level: RiskLevel = RiskLevel.LOW
        requires_approval: bool = False
        is_reversible: bool = True
        execution_timeout: int = 30
        result_schema: dict[str, Any] = Field(default_factory=dict)

    class ToolCall(BaseModel):
        tool_name: str
        input: dict[str, Any] = Field(default_factory=dict)
        correlation_id: str = Field(default_factory=lambda: uuid.uuid4().hex)

    class ToolResult(BaseModel):
        tool_name: str
        success: bool
        result: Optional[dict[str, Any]] = None
        error: Optional[str] = None
        execution_time_ms: int = 0
        requires_approval: bool = False
        approval_token: Optional[str] = None

logger = logging.getLogger(__name__)


def extract_parameters(call: Any) -> dict[str, Any]:
    """Safely extract parameters dictionary from either 'input' or 'parameters' field."""
    if hasattr(call, "input") and isinstance(call.input, dict):
        return call.input
    if hasattr(call, "parameters") and isinstance(call.parameters, dict):
        return call.parameters
    if isinstance(call, dict):
        return call.get("input") or call.get("parameters") or {}
    return {}


def is_high_risk(risk_level: Any) -> bool:
    """Return True if risk level is classified as HIGH or CRITICAL."""
    val = getattr(risk_level, "value", str(risk_level)).lower()
    return val in ("high", "critical")


def create_tool_call(
    tool_name: str,
    parameters: dict[str, Any],
    correlation_id: Optional[str] = None,
) -> ToolCall:
    """Instantiate a ToolCall matching whichever fields are declared on ToolCall."""
    cid = correlation_id or uuid.uuid4().hex
    kwargs: dict[str, Any] = {"tool_name": tool_name}

    fields = getattr(ToolCall, "model_fields", {})
    if "input" in fields:
        kwargs["input"] = parameters
    if "parameters" in fields:
        kwargs["parameters"] = parameters
    if "correlation_id" in fields:
        kwargs["correlation_id"] = cid
    if "call_id" in fields:
        kwargs["call_id"] = cid

    return ToolCall(**kwargs)


def create_tool_result(
    tool_name: str,
    success: bool,
    data: Optional[Any] = None,
    error: Optional[str] = None,
    requires_approval: bool = False,
    risk_level: Optional[Any] = None,
    approval_token: Optional[str] = None,
) -> ToolResult:
    """Instantiate a ToolResult matching whichever fields are declared on ToolResult."""
    kwargs: dict[str, Any] = {
        "tool_name": tool_name,
        "success": success,
        "requires_approval": requires_approval,
    }
    if error is not None:
        kwargs["error"] = error
    if approval_token is not None:
        kwargs["approval_token"] = approval_token

    fields = getattr(ToolResult, "model_fields", {})
    res_dict = data if isinstance(data, dict) else ({"data": data} if data is not None else None)

    if "result" in fields:
        kwargs["result"] = res_dict
    if "data" in fields:
        kwargs["data"] = data
    if "risk_level" in fields and risk_level is not None:
        kwargs["risk_level"] = risk_level

    instance = ToolResult(**kwargs)
    # Ensure instance has accessible .data property if only .result exists
    if not hasattr(instance, "data"):
        object.__setattr__(instance, "data", res_dict)
    return instance


class ToolRegistry:
    """Central registry and policy gatekeeper for all executable tools in NEXORA."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}
        self._handlers: dict[str, Callable[..., Any]] = {}
        self._execution_timeout: float = 30.0

    def register(self, definition: ToolDefinition, handler: Callable[..., Any]) -> None:
        """Register a tool definition and its executable handler."""
        self._tools[definition.name] = definition
        self._handlers[definition.name] = handler
        logger.debug("Registered tool '%s' with risk level %s", definition.name, definition.risk_level)

    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        """Retrieve tool definition by name if registered in allowlist."""
        return self._tools.get(name)

    def get_handler(self, name: str) -> Callable[..., Any]:
        """Retrieve tool execution handler, raising KeyError if not found."""
        if name not in self._handlers:
            raise KeyError(f"Tool '{name}' is not registered.")
        return self._handlers[name]

    def list_tools(self) -> list[ToolDefinition]:
        """List all currently registered tool definitions."""
        return list(self._tools.values())

    async def execute_strict(
        self,
        call: ToolCall,
        skip_approval_check: bool = False,
    ) -> ToolResult:
        """Execute tool call, raising KeyError if tool is unregistered in allowlist."""
        if call.tool_name not in self._tools:
            raise KeyError(f"Tool '{call.tool_name}' is not in the allowlist or registered.")
        return await self.execute(call, skip_approval_check)

    def get_tools_for_llm(self) -> list[dict[str, Any]]:
        """Export all registered tools in OpenAI-compatible function calling format."""
        tools_list: list[dict[str, Any]] = []
        for tool in self._tools.values():
            tools_list.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            })
        return tools_list

    def _validate_inputs(self, schema: dict[str, Any], parameters: dict[str, Any]) -> Optional[str]:
        """Validate input parameters against JSON schema requirements."""
        required_fields = schema.get("required", [])
        for field in required_fields:
            if field not in parameters:
                return f"Missing required parameter '{field}'"

        properties = schema.get("properties", {})
        for key, val in parameters.items():
            if key in properties:
                expected_type = properties[key].get("type")
                if expected_type == "string" and not isinstance(val, str):
                    return f"Parameter '{key}' must be a string, got {type(val).__name__}"
                elif expected_type == "integer" and not isinstance(val, int):
                    return f"Parameter '{key}' must be an integer, got {type(val).__name__}"
                elif expected_type == "boolean" and not isinstance(val, bool):
                    return f"Parameter '{key}' must be a boolean, got {type(val).__name__}"
                elif expected_type == "array" and not isinstance(val, list):
                    return f"Parameter '{key}' must be a list, got {type(val).__name__}"
                elif expected_type == "object" and not isinstance(val, dict):
                    return f"Parameter '{key}' must be a dict, got {type(val).__name__}"

        return None

    async def execute(
        self,
        call: ToolCall,
        skip_approval_check: bool = False,
    ) -> ToolResult:
        """Validate, authorize, and safely execute a tool call."""
        tool_name = call.tool_name
        parameters = extract_parameters(call)

        # 1. Validate tool exists in allowlist
        if tool_name not in self._tools or tool_name not in self._handlers:
            logger.warning("Rejected unlisted or forbidden tool execution: '%s'", tool_name)
            return create_tool_result(
                tool_name=tool_name,
                success=False,
                error=f"Tool '{tool_name}' is not in the allowlist or registered.",
                requires_approval=False,
            )

        definition = self._tools[tool_name]
        handler = self._handlers[tool_name]

        # 2. Check risk level — if HIGH or CRITICAL and not yet approved, flag for approval
        if is_high_risk(definition.risk_level) and not skip_approval_check:
            risk_val = getattr(definition.risk_level, "value", str(definition.risk_level))
            logger.info("Tool '%s' requires approval (Risk Level: %s)", tool_name, risk_val)
            return create_tool_result(
                tool_name=tool_name,
                success=False,
                requires_approval=True,
                risk_level=definition.risk_level,
                data={
                    "message": f"Action '{tool_name}' requires human confirmation due to {risk_val} risk level.",
                    "parameters": parameters,
                    "description": definition.description,
                },
            )

        # 3. Validate inputs against input schema
        validation_error = self._validate_inputs(definition.input_schema, parameters)
        if validation_error:
            logger.warning("Input validation failed for '%s': %s", tool_name, validation_error)
            return create_tool_result(
                tool_name=tool_name,
                success=False,
                error=f"Validation error: {validation_error}",
                risk_level=definition.risk_level,
            )

        # 4. Execute handler with timeout protection
        try:
            logger.info("Executing tool '%s' with parameters %s", tool_name, list(parameters.keys()))
            if inspect.iscoroutinefunction(handler):
                result = await asyncio.wait_for(
                    handler(**parameters),
                    timeout=self._execution_timeout,
                )
            else:
                result = await asyncio.wait_for(
                    asyncio.to_thread(handler, **parameters),
                    timeout=self._execution_timeout,
                )

            return create_tool_result(
                tool_name=tool_name,
                success=True,
                data=result,
                risk_level=definition.risk_level,
            )

        except asyncio.TimeoutError:
            err_msg = f"Tool '{tool_name}' execution timed out after {self._execution_timeout}s"
            logger.error(err_msg)
            return create_tool_result(
                tool_name=tool_name,
                success=False,
                error=err_msg,
                risk_level=definition.risk_level,
            )
        except Exception as exc:
            err_msg = f"Error executing tool '{tool_name}': {str(exc)}"
            logger.error(err_msg, exc_info=True)
            return create_tool_result(
                tool_name=tool_name,
                success=False,
                error=err_msg,
                risk_level=definition.risk_level,
            )


# Global registry instance
tool_registry = ToolRegistry()
