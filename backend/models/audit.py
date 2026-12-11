"""Audit log model for tracking operations, security events, and tool executions."""

from datetime import datetime, timezone
from typing import Optional
import uuid

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped

from ..database import Base


def generate_uuid() -> str:
    """Generate a UUID4 string."""
    return str(uuid.uuid4())


def utc_now() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


class AuditLog(Base):
    """Audit log record for sensitive operations, tool executions, and security events."""

    __tablename__ = "audit_logs"

    id: Mapped[str] = Column(String(36), primary_key=True, default=generate_uuid)
    correlation_id: Mapped[str] = Column(String(64), nullable=False, index=True)
    action_type: Mapped[str] = Column(
        String(50), nullable=False, index=True
    )  # "tool_call" | "chat" | "terraform" | "cloud_op"
    tool_name: Mapped[Optional[str]] = Column(String(100), nullable=True)
    risk_level: Mapped[str] = Column(
        String(20), nullable=False, default="low"
    )  # "low" | "medium" | "high" | "critical"
    input_summary: Mapped[str] = Column(
        Text, nullable=False, default=""
    )  # sanitized, no secrets
    result_status: Mapped[str] = Column(
        String(30), nullable=False
    )  # "success" | "failed" | "pending_approval" | "rejected"
    result_summary: Mapped[Optional[str]] = Column(Text, nullable=True)
    user_approved: Mapped[Optional[bool]] = Column(Boolean, nullable=True)
    execution_time_ms: Mapped[Optional[int]] = Column(Integer, nullable=True)
    created_at: Mapped[datetime] = Column(
        DateTime(timezone=True), nullable=False, default=utc_now, index=True
    )
