"""Audit log router for querying security events and tool audit trails."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.audit import AuditLog
from ..schemas.audit import AuditLogListResponse, AuditLogResponse

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("/logs", response_model=AuditLogListResponse)
async def list_audit_logs(
    page: int = Query(default=1, ge=1, description="Page number"),
    limit: int = Query(default=20, ge=1, le=100, description="Items per page"),
    action_type: Optional[str] = Query(default=None, description="Filter by action type"),
    risk_level: Optional[str] = Query(default=None, description="Filter by risk level"),
    correlation_id: Optional[str] = Query(default=None, description="Filter by correlation ID"),
    db: AsyncSession = Depends(get_db),
) -> AuditLogListResponse:
    """Retrieve a paginated list of audit logs with optional filtering."""
    base_query = select(AuditLog)

    if action_type:
        base_query = base_query.where(AuditLog.action_type == action_type)
    if risk_level:
        base_query = base_query.where(AuditLog.risk_level == risk_level)
    if correlation_id:
        base_query = base_query.where(AuditLog.correlation_id == correlation_id)

    # Total count
    count_stmt = select(func.count()).select_from(base_query.subquery())
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    # Paginated query
    offset = (page - 1) * limit
    paged_stmt = (
        base_query.order_by(AuditLog.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(paged_stmt)
    items = result.scalars().all()

    return AuditLogListResponse(
        items=[AuditLogResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/logs/{log_id}", response_model=AuditLogResponse)
async def get_audit_log(
    log_id: str,
    db: AsyncSession = Depends(get_db),
) -> AuditLogResponse:
    """Retrieve details of a single audit log entry by ID."""
    stmt = select(AuditLog).where(AuditLog.id == log_id)
    result = await db.execute(stmt)
    log = result.scalar_one_or_none()
    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Audit log entry '{log_id}' not found",
        )
    return AuditLogResponse.model_validate(log)
