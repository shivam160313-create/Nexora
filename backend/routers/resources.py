"""Resources router for discovering, querying, and synchronizing cloud infrastructure resources."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..database import get_db
from ..models.resource import CloudResource
from ..schemas.cloud import (
    ResourceCreateRequest,
    ResourceResponse,
    ResourceUpdateRequest,
    SyncRequest,
    SyncResponse,
)
from ..services.audit_service import record_audit_log
from ..services.cloud.factory import get_cloud_provider

logger = logging.getLogger("nexora.routers.resources")
router = APIRouter(prefix="/resources", tags=["Resources"])
settings = get_settings()


async def _populate_resources_from_provider(db: AsyncSession, provider_name: str) -> int:
    """Helper to fetch infrastructure from cloud provider and upsert into database."""
    provider = get_cloud_provider()
    now = datetime.now(timezone.utc)
    synced_count = 0

    # 1. Sync EC2
    try:
        ec2_instances = await provider.list_ec2_instances()
        for inst in ec2_instances:
            res_id = inst.get("instance_id", "")
            stmt = select(CloudResource).where(CloudResource.resource_id == res_id)
            existing = (await db.execute(stmt)).scalar_one_or_none()

            meta = {
                "instance_type": inst.get("instance_type"),
                "availability_zone": inst.get("availability_zone"),
                "public_ip": inst.get("public_ip"),
                "private_ip": inst.get("private_ip"),
                "vpc_id": inst.get("vpc_id"),
                "subnet_id": inst.get("subnet_id"),
                "tags": inst.get("tags", {}),
            }

            if not existing:
                res = CloudResource(
                    provider=provider.provider_name,
                    resource_type="ec2",
                    resource_id=res_id,
                    name=inst.get("name", res_id),
                    region=inst.get("region", "us-east-1"),
                    status=inst.get("state", "active"),
                    cost_per_month=inst.get("monthly_cost", 0.0),
                    metadata_json=json.dumps(meta),
                    last_synced_at=now,
                    created_at=now,
                )
                db.add(res)
            else:
                existing.status = inst.get("state", "active")
                existing.cost_per_month = inst.get("monthly_cost", 0.0)
                existing.metadata_json = json.dumps(meta)
                existing.last_synced_at = now
            synced_count += 1
    except Exception as exc:
        logger.warning("Error syncing EC2 instances: %s", exc)

    # 2. Sync S3
    try:
        s3_buckets = await provider.list_s3_buckets()
        for bucket in s3_buckets:
            b_name = bucket.get("bucket_name", "")
            stmt = select(CloudResource).where(CloudResource.resource_id == b_name)
            existing = (await db.execute(stmt)).scalar_one_or_none()

            meta = {
                "size_gb": bucket.get("size_gb"),
                "public_access_blocked": bucket.get("public_access_blocked"),
                "versioning_enabled": bucket.get("versioning_enabled"),
                "encryption_enabled": bucket.get("encryption_enabled"),
                "lifecycle_policy_active": bucket.get("lifecycle_policy_active", False),
            }

            if not existing:
                res = CloudResource(
                    provider=provider.provider_name,
                    resource_type="s3",
                    resource_id=b_name,
                    name=b_name,
                    region=bucket.get("region", "us-east-1"),
                    status="active",
                    cost_per_month=bucket.get("monthly_cost", 1.0),
                    metadata_json=json.dumps(meta),
                    last_synced_at=now,
                    created_at=now,
                )
                db.add(res)
            else:
                existing.metadata_json = json.dumps(meta)
                existing.last_synced_at = now
            synced_count += 1
    except Exception as exc:
        logger.warning("Error syncing S3 buckets: %s", exc)

    # 3. Sync IAM Roles
    try:
        iam_roles = await provider.list_iam_roles()
        for role in iam_roles:
            r_name = role.get("role_name", "")
            arn = role.get("arn", r_name)
            stmt = select(CloudResource).where(CloudResource.resource_id == arn)
            existing = (await db.execute(stmt)).scalar_one_or_none()

            meta = {
                "trust_policy": role.get("trust_policy"),
                "attached_policies": role.get("attached_policies", []),
            }

            if not existing:
                res = CloudResource(
                    provider=provider.provider_name,
                    resource_type="iam_role",
                    resource_id=arn,
                    name=r_name,
                    region="global",
                    status="active",
                    cost_per_month=0.0,
                    metadata_json=json.dumps(meta),
                    last_synced_at=now,
                    created_at=now,
                )
                db.add(res)
            else:
                existing.metadata_json = json.dumps(meta)
                existing.last_synced_at = now
            synced_count += 1
    except Exception as exc:
        logger.warning("Error syncing IAM roles: %s", exc)

    await db.flush()
    return synced_count


@router.get("", response_model=List[ResourceResponse])
async def list_resources(
    resource_type: Optional[str] = Query(default=None, description="Filter by type (ec2, s3, iam_role)"),
    status: Optional[str] = Query(default=None, description="Filter by status (running, stopped, active)"),
    region: Optional[str] = Query(default=None, description="Filter by cloud region"),
    db: AsyncSession = Depends(get_db),
) -> List[ResourceResponse]:
    """List tracked cloud resources with optional type, status, and region filters."""
    stmt = select(CloudResource)
    if resource_type:
        stmt = stmt.where(CloudResource.resource_type == resource_type)
    if status:
        stmt = stmt.where(CloudResource.status == status)
    if region:
        stmt = stmt.where(CloudResource.region == region)

    stmt = stmt.order_by(CloudResource.name.asc())
    result = await db.execute(stmt)
    resources = result.scalars().all()

    # If DB is empty, auto-sync initial inventory from cloud provider
    if not resources and not resource_type and not status and not region:
        await _populate_resources_from_provider(db, settings.CLOUD_PROVIDER)
        result = await db.execute(select(CloudResource).order_by(CloudResource.name.asc()))
        resources = result.scalars().all()

    return [ResourceResponse.model_validate(res) for res in resources]


@router.get("/summary", response_model=Dict[str, Any])
async def get_resources_summary(
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Retrieve aggregate counts and distribution of resources by type and status."""
    total_result = await db.execute(select(func.count(CloudResource.id)))
    total = total_result.scalar() or 0

    if total == 0:
        await _populate_resources_from_provider(db, settings.CLOUD_PROVIDER)
        total_result = await db.execute(select(func.count(CloudResource.id)))
        total = total_result.scalar() or 0

    # Group by resource_type
    type_stmt = select(CloudResource.resource_type, func.count(CloudResource.id)).group_by(CloudResource.resource_type)
    type_rows = (await db.execute(type_stmt)).all()
    by_type = {row[0]: row[1] for row in type_rows}

    # Group by status
    status_stmt = select(CloudResource.status, func.count(CloudResource.id)).group_by(CloudResource.status)
    status_rows = (await db.execute(status_stmt)).all()
    by_status = {row[0]: row[1] for row in status_rows}

    # Total monthly cost
    cost_stmt = select(func.sum(CloudResource.cost_per_month))
    total_cost = (await db.execute(cost_stmt)).scalar() or 0.0

    return {
        "total_resources": total,
        "by_type": by_type,
        "by_status": by_status,
        "total_monthly_cost": round(total_cost, 2),
        "cloud_provider": settings.CLOUD_PROVIDER,
    }


@router.get("/{resource_id}", response_model=ResourceResponse)
async def get_resource(
    resource_id: str,
    db: AsyncSession = Depends(get_db),
) -> ResourceResponse:
    """Retrieve a single cloud resource by ID or cloud resource_id."""
    stmt = select(CloudResource).where(
        (CloudResource.id == resource_id) | (CloudResource.resource_id == resource_id)
    )
    result = await db.execute(stmt)
    res = result.scalar_one_or_none()

    if not res:
        # Check directly with cloud provider
        provider = get_cloud_provider()
        try:
            desc = await provider.describe_instance(resource_id)
            return ResourceResponse(
                id=resource_id,
                provider=provider.provider_name,
                resource_type="ec2",
                resource_id=desc["instance_id"],
                name=desc["name"],
                region=desc["region"],
                status=desc["state"],
                metadata=desc,
                cost_per_month=desc.get("monthly_cost", 0.0),
                last_synced_at=datetime.now(timezone.utc),
                created_at=datetime.now(timezone.utc),
            )
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Resource '{resource_id}' not found",
            )

    return ResourceResponse.model_validate(res)


@router.get("/{resource_id}/metrics", response_model=List[Dict[str, Any]])
async def get_resource_metrics(
    resource_id: str,
    metric_name: str = Query(default="CPUUtilization", description="CloudWatch metric name"),
    hours: int = Query(default=24, ge=1, le=168, description="Historical timespan in hours"),
) -> List[Dict[str, Any]]:
    """Retrieve CloudWatch metric datapoints for the specified resource."""
    provider = get_cloud_provider()
    try:
        metrics = await provider.get_resource_metrics(
            resource_id=resource_id,
            metric_name=metric_name,
            hours=hours,
        )
        return metrics
    except Exception as exc:
        logger.error("Failed to query metrics for %s: %s", resource_id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query metrics for '{resource_id}'",
        )


@router.post("/sync", response_model=SyncResponse)
async def sync_resources(
    payload: SyncRequest = SyncRequest(),
    db: AsyncSession = Depends(get_db),
) -> SyncResponse:
    """Trigger infrastructure sync from active cloud provider into NEXORA database."""
    now = datetime.now(timezone.utc)
    provider = get_cloud_provider()
    synced_count = await _populate_resources_from_provider(db, provider.provider_name)
    await record_audit_log(
        db,
        action_type="cloud_op",
        tool_name="sync_resources",
        risk_level="low",
        input_summary=f"Synchronized cloud inventory (provider={provider.provider_name})",
        result_status="success",
        result_summary=f"Synced {synced_count} resources",
    )

    return SyncResponse(
        status="success",
        provider=provider.provider_name,
        resources_synced=synced_count,
        synced_at=now,
        message=f"Synchronized {synced_count} infrastructure resources from {provider.provider_name.upper()}.",
    )


DEFAULT_TYPE_COSTS = {
    "ec2": 33.41,
    "s3": 1.04,
    "rds": 45.60,
    "lambda": 2.50,
    "iam_role": 0.0,
}


@router.post("", response_model=ResourceResponse, status_code=status.HTTP_201_CREATED)
async def create_resource(
    payload: ResourceCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> ResourceResponse:
    """Simulate provisioning a new cloud resource in local SQLite demo inventory."""
    now = datetime.now(timezone.utc)
    provider = get_cloud_provider()
    rtype = payload.resource_type.lower().strip()
    prefix = "i-0sim" if rtype == "ec2" else ("arn:aws:iam::123456789012:role/" if rtype == "iam_role" else f"{rtype}-")
    generated_id = f"{prefix}{uuid.uuid4().hex[:10]}" if rtype != "s3" else payload.name.lower().replace(" ", "-")
    cost = payload.cost_per_month if payload.cost_per_month is not None else DEFAULT_TYPE_COSTS.get(rtype, 15.0)
    meta = {**payload.metadata, "is_simulated": True, "created_via": "nexora_demo"}

    resource = CloudResource(
        id=str(uuid.uuid4()),
        provider=provider.provider_name,
        resource_type=rtype,
        resource_id=generated_id,
        name=payload.name.strip(),
        region=payload.region.strip() or "us-east-1",
        status=payload.status.strip() or ("active" if rtype in ("s3", "iam_role") else "running"),
        metadata_json=json.dumps(meta),
        cost_per_month=round(float(cost), 2),
        last_synced_at=now,
        created_at=now,
    )
    db.add(resource)
    await db.flush()

    await record_audit_log(
        db,
        action_type="cloud_op",
        tool_name="create_resource_demo",
        risk_level="medium",
        input_summary=f"Created simulated {rtype} '{resource.name}' in {resource.region}",
        result_status="success",
        result_summary=f"Resource ID={resource.resource_id} (simulated)",
    )
    return ResourceResponse.model_validate(resource)


@router.patch("/{resource_id}", response_model=ResourceResponse)
async def update_resource(
    resource_id: str,
    payload: ResourceUpdateRequest,
    db: AsyncSession = Depends(get_db),
) -> ResourceResponse:
    """Simulate updating status/configuration of an existing cloud resource."""
    stmt = select(CloudResource).where(
        (CloudResource.id == resource_id) | (CloudResource.resource_id == resource_id)
    )
    res = (await db.execute(stmt)).scalar_one_or_none()
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Resource '{resource_id}' not found")

    prev_status = res.status
    if payload.name is not None:
        res.name = payload.name.strip()
    if payload.status is not None:
        res.status = payload.status.strip()
        if res.resource_type == "ec2":
            if res.status == "stopped":
                res.cost_per_month = 0.0
            elif res.status == "running" and (res.cost_per_month or 0.0) == 0.0:
                res.cost_per_month = 33.41
    if payload.region is not None:
        res.region = payload.region.strip()
    if payload.cost_per_month is not None:
        res.cost_per_month = round(float(payload.cost_per_month), 2)
    if payload.metadata is not None:
        try:
            existing_meta = json.loads(res.metadata_json or "{}")
        except Exception:
            existing_meta = {}
        existing_meta.update(payload.metadata)
        res.metadata_json = json.dumps(existing_meta)
    res.last_synced_at = datetime.now(timezone.utc)
    await db.flush()

    await record_audit_log(
        db,
        action_type="cloud_op",
        tool_name="update_resource_demo",
        risk_level="medium",
        input_summary=f"Updated {res.name} ({res.resource_id}): {prev_status} -> {res.status}",
        result_status="success",
        result_summary="Simulated state transition saved",
    )
    return ResourceResponse.model_validate(res)


@router.delete("/{resource_id}", status_code=status.HTTP_200_OK)
async def delete_resource(
    resource_id: str,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Simulate removing a cloud resource from local demo inventory."""
    stmt = select(CloudResource).where(
        (CloudResource.id == resource_id) | (CloudResource.resource_id == resource_id)
    )
    res = (await db.execute(stmt)).scalar_one_or_none()
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Resource '{resource_id}' not found")

    res_name = res.name
    res_cid = res.resource_id
    await db.delete(res)
    await db.flush()

    await record_audit_log(
        db,
        action_type="cloud_op",
        tool_name="delete_resource_demo",
        risk_level="high",
        input_summary=f"Deleted simulated resource '{res_name}' ({res_cid})",
        result_status="success",
        result_summary="Removed from local SQLite demo inventory",
        user_approved=True,
    )
    return {"status": "deleted", "resource_id": res_cid, "name": res_name, "is_simulated": True}
