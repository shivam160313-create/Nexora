"""Audit logging helper for recording meaningful NEXORA operations in SQLite."""

from __future__ import annotations

import logging
from typing import Optional
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from ..models.audit import AuditLog

logger = logging.getLogger("nexora.audit")


async def record_audit_log(
    db: AsyncSession,
    *,
    action_type: str,
    input_summary: str,
    result_status: str = "success",
    risk_level: str = "low",
    tool_name: Optional[str] = None,
    result_summary: Optional[str] = None,
    user_approved: Optional[bool] = None,
    execution_time_ms: Optional[int] = None,
    correlation_id: Optional[str] = None,
) -> AuditLog:
    """Create and stage an AuditLog record in the active async session."""
    entry = AuditLog(
        id=str(uuid.uuid4()),
        correlation_id=correlation_id or uuid.uuid4().hex[:16],
        action_type=action_type[:50],
        tool_name=tool_name[:100] if tool_name else None,
        risk_level=risk_level[:20],
        input_summary=input_summary[:2000],
        result_status=result_status[:30],
        result_summary=result_summary[:2000] if result_summary else None,
        user_approved=user_approved,
        execution_time_ms=execution_time_ms,
    )
    db.add(entry)
    try:
        await db.flush()
    except Exception as exc:
        logger.warning("Failed to flush audit log entry: %s", exc)
    return entry
