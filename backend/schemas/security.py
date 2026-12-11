"""Schemas for security posture checks, compliance findings, and scan reports."""

from datetime import datetime
from typing import List

from pydantic import BaseModel, Field


class SecurityFinding(BaseModel):
    """An individual security posture rule result."""

    id: str
    severity: str = Field(
        ..., description="'critical' | 'high' | 'medium' | 'low' | 'info'"
    )
    check_id: str
    resource_type: str
    resource_name: str
    description: str
    recommendation: str
    passed: bool


class SecurityScanResponse(BaseModel):
    """Overall security scan report."""

    scan_id: str
    scanned_at: datetime
    total_checks: int
    passed: int
    failed: int
    findings: List[SecurityFinding]
    overall_score: int = Field(..., ge=0, le=100, description="Score from 0 to 100")
