"""Schemas for tool registry, tool execution, safety guards, and approval workflows."""

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    """Categorization of blast radius and security risk."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ToolDefinition(BaseModel):
    """Metadata schema defining a registered agent tool."""

    name: str
    description: str
    input_schema: Dict[str, Any]
    permission_requirements: List[str] = Field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW
    requires_approval: bool = False
    is_reversible: bool = True
    execution_timeout: int = 30  # seconds
    result_schema: Dict[str, Any] = Field(default_factory=dict)


class ToolCall(BaseModel):
    """Payload representing a tool invocation request."""

    tool_name: str
    input: Dict[str, Any]
    correlation_id: str


class ToolResult(BaseModel):
    """Result of a tool execution with performance and safety metadata."""

    tool_name: str
    success: bool
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time_ms: int = 0
    requires_approval: bool = False
    approval_token: Optional[str] = None


class ApprovalRequest(BaseModel):
    """Payload submitted by user to approve or deny high-risk actions."""

    approval_token: str
    approved: bool
    reason: Optional[str] = None
