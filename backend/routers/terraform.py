"""Terraform router for HCL generation, validation, planning, simulated apply, and security audits."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from pathlib import Path
import re
import tempfile
from typing import Any, Dict, List, Union
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..database import get_db
from ..models.deployment import Deployment
from ..schemas.security import SecurityScanResponse
from ..schemas.terraform import (
    DeploymentResponse,
    TerraformApplyRequest,
    TerraformFile,
    TerraformGenerateRequest,
    TerraformGenerateResponse,
    TerraformPlanResponse,
    TerraformValidateRequest,
    TerraformValidateResponse,
)
from ..services.audit_service import record_audit_log
from ..services.terraform.generator import TerraformGenerator
from ..services.terraform.scanner import TerraformScanner
from ..services.terraform.validator import TerraformValidator

logger = logging.getLogger("nexora.routers.terraform")
router = APIRouter(prefix="/terraform", tags=["Terraform"])
settings = get_settings()

_generator = TerraformGenerator()
_validator = TerraformValidator()
_scanner = TerraformScanner()


def _extract_files(payload: Union[TerraformValidateRequest, List[TerraformFile]]) -> List[TerraformFile]:
    if isinstance(payload, list):
        return payload
    return payload.files


def _iso(dt: datetime | None) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def _serialize_deployment(dep: Deployment) -> DeploymentResponse:
    return DeploymentResponse(
        id=dep.id,
        name=dep.name,
        description=dep.description,
        provider=dep.provider,
        region=dep.region,
        status=dep.status,
        terraform_plan=dep.terraform_plan,
        terraform_config=dep.terraform_config,
        initiated_by=dep.initiated_by,
        created_at=_iso(dep.created_at) or datetime.now(timezone.utc).isoformat(),
        completed_at=_iso(dep.completed_at),
        error_message=dep.error_message,
        is_simulated=True,
    )


def _count_hcl_resources(files: List[TerraformFile]) -> list[tuple[str, str]]:
    """Extract (resource_type, resource_name) pairs from HCL blocks for accurate plan/apply simulation."""
    found: list[tuple[str, str]] = []
    pattern = re.compile(r'resource\s+"([^"]+)"\s+"([^"]+)"')
    for f in files:
        for match in pattern.finditer(f.content):
            found.append((match.group(1), match.group(2)))
    return found


@router.post("/generate", response_model=TerraformGenerateResponse, status_code=status.HTTP_200_OK)
async def generate_terraform(
    payload: TerraformGenerateRequest,
    db: AsyncSession = Depends(get_db),
) -> TerraformGenerateResponse:
    """Synthesize modular, security-hardened Terraform configurations from natural language requirements."""
    res = await _generator.generate(
        description=payload.description,
        provider=payload.provider,
        region=payload.region,
        language=payload.language,
    )
    await record_audit_log(
        db,
        action_type="terraform",
        tool_name="generate_terraform",
        risk_level="low",
        input_summary=f"Generated Terraform for: {payload.description[:180]}",
        result_status="success",
        result_summary=f"{len(res.files)} files generated",
    )
    return res


@router.post("/validate", response_model=TerraformValidateResponse)
async def validate_terraform(
    payload: TerraformValidateRequest,
    db: AsyncSession = Depends(get_db),
) -> TerraformValidateResponse:
    """Run format and syntax validation on provided Terraform files."""
    with tempfile.TemporaryDirectory(prefix="nexora_tf_val_") as tmp_dir:
        work_dir = Path(tmp_dir)
        res = await _validator.validate(payload.files, work_dir)
    await record_audit_log(
        db,
        action_type="terraform",
        tool_name="validate_terraform",
        risk_level="low",
        input_summary=f"Validated {len(payload.files)} Terraform file(s)",
        result_status="success" if res.valid else "failed",
        result_summary="Valid HCL" if res.valid else f"{len(res.errors)} error(s)",
    )
    return res


@router.post("/plan", response_model=TerraformPlanResponse)
async def plan_terraform(
    payload: Union[TerraformValidateRequest, List[TerraformFile]],
    db: AsyncSession = Depends(get_db),
) -> TerraformPlanResponse:
    """Generate dry-run execution plan without applying infrastructure mutations."""
    files = _extract_files(payload)
    with tempfile.TemporaryDirectory(prefix="nexora_tf_plan_") as tmp_dir:
        work_dir = Path(tmp_dir)
        for tf_file in files:
            target_path = work_dir / Path(tf_file.filename).name
            target_path.write_text(tf_file.content, encoding="utf-8")

        res = await _validator.plan(work_dir)
        # If terraform binary wasn't installed, enrich simulated plan with actual parsed HCL resources
        hcl_resources = _count_hcl_resources(files)
        if not _validator._find_terraform() and hcl_resources:
            blocks = "\n".join(
                f'  # {rtype}.{rname} will be created\n  + resource "{rtype}" "{rname}" {{\n      + id = (known after simulated apply)\n    }}'
                for rtype, rname in hcl_resources
            )
            res.resources_to_add = len(hcl_resources)
            res.estimated_cost = f"${len(hcl_resources) * 18.50:.2f}/mo (estimated)"
            res.plan_output = (
                "[SIMULATED DRY-RUN PLAN — No real cloud resources modified]\n\n"
                "Terraform execution plan preview:\n"
                "Resource actions are indicated with the following symbols:\n"
                "  + create\n\n"
                f"{blocks}\n\n"
                f"Plan: {len(hcl_resources)} to add, 0 to change, 0 to destroy.\n"
            )
        res.is_simulated = not bool(_validator._find_terraform())

    await record_audit_log(
        db,
        action_type="terraform",
        tool_name="plan_terraform",
        risk_level="low",
        input_summary=f"Planned {len(files)} Terraform file(s)",
        result_status="success",
        result_summary=f"+{res.resources_to_add} ~{res.resources_to_change} -{res.resources_to_destroy} (simulated={res.is_simulated})",
    )
    return res


@router.post("/apply", response_model=DeploymentResponse, status_code=status.HTTP_201_CREATED)
async def apply_terraform(
    payload: TerraformApplyRequest,
    db: AsyncSession = Depends(get_db),
) -> DeploymentResponse:
    """Simulate Terraform apply execution and persist deployment record in SQLite."""
    now = datetime.now(timezone.utc)
    hcl_resources = _count_hcl_resources(payload.files)
    count = len(hcl_resources) or 1
    resource_summary = ", ".join(f"{t}.{n}" for t, n in hcl_resources) if hcl_resources else "simulated_module"

    apply_log = (
        "[SIMULATED TERRAFORM APPLY — Local Demo Mode]\n"
        f"Deployment: {payload.name} ({payload.provider}/{payload.region})\n"
        f"Resources simulated: {resource_summary}\n\n"
        f"Apply complete! Resources: {count} added, 0 changed, 0 destroyed.\n"
        "Note: No live AWS infrastructure was provisioned."
    )
    combined_hcl = "\n\n".join(f"# --- {f.filename} ---\n{f.content}" for f in payload.files)

    dep = Deployment(
        id=str(uuid.uuid4()),
        name=payload.name.strip(),
        description=payload.description.strip(),
        provider=payload.provider.strip(),
        region=payload.region.strip(),
        status="success",
        terraform_plan=apply_log,
        terraform_config=combined_hcl[:20000],
        initiated_by="nexora-demo-user",
        approved_at=now,
        started_at=now,
        completed_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(dep)
    await db.flush()

    await record_audit_log(
        db,
        action_type="terraform",
        tool_name="apply_terraform_demo",
        risk_level="high",
        input_summary=f"Simulated apply '{dep.name}' ({count} resource(s) in {dep.region})",
        result_status="success",
        result_summary=f"Deployment {dep.id} completed (simulated)",
        user_approved=True,
    )
    return _serialize_deployment(dep)


@router.get("/deployments", response_model=List[DeploymentResponse])
async def list_deployments(
    db: AsyncSession = Depends(get_db),
) -> List[DeploymentResponse]:
    """List Terraform apply/deployment execution history from SQLite."""
    stmt = select(Deployment).order_by(Deployment.created_at.desc()).limit(50)
    rows = (await db.execute(stmt)).scalars().all()
    return [_serialize_deployment(row) for row in rows]


@router.post("/deployments/{deployment_id}/rollback", response_model=DeploymentResponse)
async def rollback_deployment(
    deployment_id: str,
    db: AsyncSession = Depends(get_db),
) -> DeploymentResponse:
    """Simulate rolling back a recorded Terraform deployment."""
    stmt = select(Deployment).where(Deployment.id == deployment_id)
    dep = (await db.execute(stmt)).scalar_one_or_none()
    if not dep:
        raise HTTPException(status_code=404, detail=f"Deployment '{deployment_id}' not found")

    now = datetime.now(timezone.utc)
    dep.status = "rolled_back"
    dep.updated_at = now
    dep.terraform_plan = (dep.terraform_plan or "") + f"\n\n[SIMULATED ROLLBACK at {now.isoformat()}] State reverted."
    await db.flush()

    await record_audit_log(
        db,
        action_type="terraform",
        tool_name="rollback_deployment_demo",
        risk_level="high",
        input_summary=f"Simulated rollback for deployment '{dep.name}' ({dep.id})",
        result_status="success",
        result_summary="Status updated to rolled_back",
        user_approved=True,
    )
    return _serialize_deployment(dep)


@router.post("/scan", response_model=SecurityScanResponse)
async def scan_terraform(
    payload: Union[TerraformValidateRequest, List[TerraformFile]],
    db: AsyncSession = Depends(get_db),
) -> SecurityScanResponse:
    """Execute Checkov security and CIS benchmark audit on provided Terraform files."""
    files = _extract_files(payload)
    with tempfile.TemporaryDirectory(prefix="nexora_tf_scan_") as tmp_dir:
        work_dir = Path(tmp_dir)
        for tf_file in files:
            target_path = work_dir / Path(tf_file.filename).name
            target_path.write_text(tf_file.content, encoding="utf-8")

        res = await _scanner.scan(work_dir)

    await record_audit_log(
        db,
        action_type="terraform",
        tool_name="scan_terraform_security",
        risk_level="low",
        input_summary=f"Security scanned {len(files)} Terraform file(s)",
        result_status="success",
        result_summary=f"Score={res.overall_score}%, Passed={res.passed}, Failed={res.failed}",
    )
    return res


@router.get("/templates", response_model=List[Dict[str, Any]])
async def list_templates() -> List[Dict[str, Any]]:
    """List curated, production-vetted Terraform templates for immediate scaffolding."""
    return _generator.list_templates()
