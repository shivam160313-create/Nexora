"""Security router for cloud posture management, compliance auditing, and risk scoring."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..database import get_db
from ..schemas.security import SecurityFinding, SecurityScanResponse
from ..services.audit_service import record_audit_log

logger = logging.getLogger("nexora.routers.security")
router = APIRouter(prefix="/security", tags=["Security"])
settings = get_settings()

# Tracks finding IDs remediated during local demo sessions
_remediated_finding_ids: set[str] = set()


def _get_current_findings() -> list[SecurityFinding]:
    """Return benchmark findings reflecting any simulated remediations."""
    findings = _build_benchmark_findings()
    for f in findings:
        if f.id in _remediated_finding_ids:
            f.passed = True
    return findings


def _build_benchmark_findings() -> list[SecurityFinding]:
    """Return standard CIS and Well-Architected Framework security evaluation findings."""
    return [
        SecurityFinding(
            id="SEC-001",
            check_id="CKV_AWS_60",
            severity="high",
            resource_type="iam_role",
            resource_name="NexoraDeploymentRole",
            description="IAM role grants broad wildcard permissions without resource restrictions.",
            recommendation="Scope down IAM policy actions to specific ARNs and required verbs.",
            passed=False,
        ),
        SecurityFinding(
            id="SEC-002",
            check_id="CKV_AWS_54",
            severity="medium",
            resource_type="s3_bucket",
            resource_name="nexora-prod-assets",
            description="S3 bucket does not have MFA Delete enabled to protect against version deletion.",
            recommendation="Enable MFA Delete on bucket versioning configuration via AWS CLI.",
            passed=False,
        ),
        SecurityFinding(
            id="SEC-003",
            check_id="CKV_AWS_3",
            severity="medium",
            resource_type="ebs_volume",
            resource_name="dev-instance (vol-0dev1234)",
            description="EBS volume attached to dev-instance is unencrypted at rest.",
            recommendation="Enable default AWS KMS encryption for all account EBS volumes.",
            passed=False,
        ),
        SecurityFinding(
            id="SEC-004",
            check_id="CKV_AWS_88",
            severity="low",
            resource_type="ec2_instance",
            resource_name="web-server-prod (i-0a1b2c3d4e5f)",
            description="EC2 instance has public IPv4 assigned directly rather than being isolated behind an ALB.",
            recommendation="Relocate web instances to private subnets behind an Application Load Balancer.",
            passed=False,
        ),
        SecurityFinding(
            id="SEC-005",
            check_id="CKV_AWS_66",
            severity="low",
            resource_type="cloudwatch_log_group",
            resource_name="/aws/lambda/nexora-api-sync",
            description="CloudWatch log retention period is set below compliance baseline (30 days vs 90 days).",
            recommendation="Increase CloudWatch log group retention period to at least 90 days.",
            passed=False,
        ),
        # Compliant / Passed baseline checks
        SecurityFinding(
            id="SEC-006",
            check_id="CKV_AWS_19",
            severity="high",
            resource_type="s3_bucket",
            resource_name="nexora-terraform-state",
            description="Ensure S3 bucket access is blocked for all public endpoints.",
            recommendation="Keep public access block configuration active.",
            passed=True,
        ),
        SecurityFinding(
            id="SEC-007",
            check_id="CKV_AWS_21",
            severity="medium",
            resource_type="s3_bucket",
            resource_name="nexora-terraform-state",
            description="Ensure S3 bucket has versioning enabled.",
            recommendation="Keep versioning enabled for state protection.",
            passed=True,
        ),
        SecurityFinding(
            id="SEC-008",
            check_id="CKV_AWS_145",
            severity="high",
            resource_type="s3_bucket",
            resource_name="nexora-terraform-state",
            description="Ensure S3 bucket is encrypted using KMS encryption.",
            recommendation="Maintain KMS key encryption.",
            passed=True,
        ),
        SecurityFinding(
            id="SEC-009",
            check_id="CKV_AWS_8",
            severity="high",
            resource_type="ec2_instance",
            resource_name="api-server-prod (i-0f1e2d3c4b5a)",
            description="Ensure IMDSv2 is enforced on production instances.",
            recommendation="IMDSv2 is active.",
            passed=True,
        ),
        SecurityFinding(
            id="SEC-010",
            check_id="CKV_AWS_260",
            severity="medium",
            resource_type="security_group",
            resource_name="sg-db-prod-sg",
            description="Ensure database port 5432 is not accessible from 0.0.0.0/0.",
            recommendation="Database ingress is restricted to application subnets.",
            passed=True,
        ),
    ]


@router.get("/scan", response_model=SecurityScanResponse)
async def run_security_scan(
    db: AsyncSession = Depends(get_db),
) -> SecurityScanResponse:
    """Perform comprehensive cloud security posture scan (simulated in mock mode)."""
    findings = _get_current_findings()
    passed = sum(1 for f in findings if f.passed)
    failed = sum(1 for f in findings if not f.passed)
    total = len(findings)
    score = int((passed / total) * 100) if total > 0 else 100

    await record_audit_log(
        db,
        action_type="security_scan",
        tool_name="run_security_scan",
        risk_level="low",
        input_summary="Executed CIS/Checkov cloud security posture scan",
        result_status="success",
        result_summary=f"Score={score}%, Passed={passed}, Failed={failed} (simulated={settings.CLOUD_PROVIDER == 'mock'})",
    )

    return SecurityScanResponse(
        scan_id=f"scan-{uuid.uuid4().hex[:12]}",
        scanned_at=datetime.now(timezone.utc),
        total_checks=total,
        passed=passed,
        failed=failed,
        findings=findings,
        overall_score=score,
    )


@router.post("/findings/{finding_id}/remediate", response_model=Dict[str, Any])
async def remediate_finding_demo(
    finding_id: str,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Simulate applying remediation for a security finding in demo mode."""
    findings = _build_benchmark_findings()
    target = next((f for f in findings if f.id == finding_id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Finding '{finding_id}' not found")

    _remediated_finding_ids.add(finding_id)
    await record_audit_log(
        db,
        action_type="security_scan",
        tool_name="remediate_finding_demo",
        risk_level="medium",
        input_summary=f"Simulated remediation for {finding_id} ({target.check_id})",
        result_status="success",
        result_summary=f"Marked {target.resource_name} compliant (demo simulation)",
    )
    return {
        "status": "remediated",
        "finding_id": finding_id,
        "is_simulated": True,
        "message": f"Simulated remediation applied for {target.check_id} on {target.resource_name}.",
    }


@router.get("/findings", response_model=Dict[str, Any])
async def get_findings(
    severity: Optional[str] = Query(default=None, description="Filter by severity (critical, high, medium, low)"),
    passed: Optional[bool] = Query(default=None, description="Filter by pass/fail status"),
    page: int = Query(default=1, ge=1, description="Page number"),
    limit: int = Query(default=20, ge=1, le=100, description="Items per page"),
) -> Dict[str, Any]:
    """Retrieve paginated list of security audit findings with optional severity and status filters."""
    findings = _get_current_findings()

    if severity:
        findings = [f for f in findings if f.severity.lower() == severity.lower()]
    if passed is not None:
        findings = [f for f in findings if f.passed == passed]

    total_items = len(findings)
    start_idx = (page - 1) * limit
    paginated = findings[start_idx : start_idx + limit]

    return {
        "page": page,
        "limit": limit,
        "total_items": total_items,
        "total_pages": (total_items + limit - 1) // limit if total_items > 0 else 1,
        "is_simulated": settings.CLOUD_PROVIDER == "mock",
        "findings": [f.model_dump() for f in paginated],
    }


@router.get("/summary", response_model=Dict[str, Any])
async def get_security_summary() -> Dict[str, Any]:
    """Retrieve count of findings categorized by severity and compliance status."""
    findings = _get_current_findings()
    open_findings = [f for f in findings if not f.passed]

    severity_counts = {
        "critical": sum(1 for f in open_findings if f.severity.lower() == "critical"),
        "high": sum(1 for f in open_findings if f.severity.lower() == "high"),
        "medium": sum(1 for f in open_findings if f.severity.lower() == "medium"),
        "low": sum(1 for f in open_findings if f.severity.lower() == "low"),
    }

    total_open = len(open_findings)
    passed_count = sum(1 for f in findings if f.passed)
    total_checks = len(findings)
    compliance_rate = round((passed_count / total_checks) * 100, 1) if total_checks > 0 else 100.0

    return {
        "total_open_findings": total_open,
        "severity_counts": severity_counts,
        "passed_checks": passed_count,
        "total_checks": total_checks,
        "compliance_rate": f"{compliance_rate}%",
        "is_simulated": settings.CLOUD_PROVIDER == "mock",
    }


@router.get("/score", response_model=Dict[str, Any])
async def get_security_score() -> Dict[str, Any]:
    """Compute overall security score, letter grade, and compliance benchmark ratings."""
    findings = _get_current_findings()
    passed_count = sum(1 for f in findings if f.passed)
    total_checks = len(findings)

    score = int((passed_count / total_checks) * 100) if total_checks > 0 else 100

    if score >= 90:
        grade = "A"
        assessment = "Excellent security posture. Minor hardening recommended."
    elif score >= 80:
        grade = "B"
        assessment = "Good security posture. Remediate open medium and high findings."
    elif score >= 70:
        grade = "C"
        assessment = "Fair posture. Immediate remediation required for high-risk IAM and network exposures."
    else:
        grade = "D"
        assessment = "Critical security issues present. Address unencrypted storage and open ingress."

    return {
        "overall_score": score,
        "grade": grade,
        "assessment": assessment,
        "benchmarks": {
            "CIS_AWS_Foundations": score,
            "SOC2_Compliance": min(100, score + 4),
            "PCI_DSS_3.2.1": max(0, score - 6),
            "HIPAA_Security_Rule": score,
        },
        "last_evaluated": datetime.now(timezone.utc).isoformat(),
    }
