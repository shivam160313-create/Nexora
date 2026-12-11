"""Schemas for audit log querying and reporting."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    """Serialized audit log record."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    correlation_id: str
    action_type: str
    tool_name: Optional[str] = None
    risk_level: str
    input_summary: str
    result_status: str
    result_summary: Optional[str] = None
    user_approved: Optional[bool] = None
    execution_time_ms: Optional[int] = None
    created_at: datetime


class AuditLogListResponse(BaseModel):
    """Paginated list of audit logs."""

    items: List[AuditLogResponse]
    total: int
    page: int
    limit: int
