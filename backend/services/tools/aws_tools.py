"""AWS Cloud Infrastructure Tools for NEXORA.

Implements read-only and operational AWS tools with automatic fallback
to mock data when running in mock cloud mode or without active credentials.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any, Optional

from .registry import RiskLevel, ToolDefinition, tool_registry

logger = logging.getLogger(__name__)


def _is_aws_mode() -> bool:
    """Check if AWS provider is active and credentials exist."""
    mode = os.getenv("CLOUD_PROVIDER", "mock").lower()
    return mode == "aws"


# ---------------------------------------------------------------------------
# Tool Handlers
# ---------------------------------------------------------------------------

async def handle_list_ec2_instances(
    region: str = "us-east-1",
    status: Optional[str] = None,
) -> dict[str, Any]:
    """List EC2 instances in the specified region."""
    if _is_aws_mode():
        try:
            import boto3
            ec2 = boto3.client("ec2", region_name=region)
            filters = []
            if status:
                filters.append({"Name": "instance-state-name", "Values": [status]})
            response = ec2.describe_instances(Filters=filters)
            instances = []
            for res in response.get("Reservations", []):
                for inst in res.get("Instances", []):
                    name = next((t["Value"] for t in inst.get("Tags", []) if t["Key"] == "Name"), "")
                    instances.append({
                        "instance_id": inst.get("InstanceId"),
                        "name": name,
                        "type": inst.get("InstanceType"),
                        "state": inst.get("State", {}).get("Name"),
                        "private_ip": inst.get("PrivateIpAddress"),
                        "public_ip": inst.get("PublicIpAddress"),
                        "launch_time": str(inst.get("LaunchTime")),
                        "region": region,
                    })
            return {"instances": instances, "total": len(instances), "source": "aws"}
        except Exception as exc:
            logger.warning("AWS API list_ec2_instances failed, falling back to mock: %s", type(exc).__name__)

    # Mock Data Fallback
    mock_instances = [
        {
            "instance_id": "i-0a89f72b9c1d3e4f5",
            "name": "nexora-api-gateway",
            "type": "t3.medium",
            "state": "running",
            "private_ip": "10.0.1.45",
            "public_ip": "54.210.88.19",
            "launch_time": "2026-11-10T08:00:00Z",
            "region": region,
        },
        {
            "instance_id": "i-0b33c11d4e5f6a7b8",
            "name": "nexora-worker-pool-1",
            "type": "c6i.large",
            "state": "running",
            "private_ip": "10.0.2.112",
            "public_ip": None,
            "launch_time": "2026-11-12T14:30:00Z",
            "region": region,
        },
        {
            "instance_id": "i-0c99a22e8f1d2c3b4",
            "name": "nexora-cache-redis",
            "type": "r6g.large",
            "state": "running",
            "private_ip": "10.0.3.204",
            "public_ip": None,
            "launch_time": "2026-11-05T04:15:00Z",
            "region": region,
        },
    ]
    if status:
        mock_instances = [inst for inst in mock_instances if inst["state"] == status]
    return {"instances": mock_instances, "total": len(mock_instances), "source": "mock"}


async def handle_list_s3_buckets(prefix: Optional[str] = None) -> dict[str, Any]:
    """List S3 buckets in the AWS account."""
    if _is_aws_mode():
        try:
            import boto3
            s3 = boto3.client("s3")
            response = s3.list_buckets()
            buckets = [
                {
                    "name": b["Name"],
                    "creation_date": b["CreationDate"].isoformat(),
                }
                for b in response.get("Buckets", [])
            ]
            if prefix:
                buckets = [b for b in buckets if b["name"].startswith(prefix)]
            return {"buckets": buckets, "total": len(buckets), "source": "aws"}
        except Exception as exc:
            logger.warning("AWS API list_s3_buckets failed, falling back to mock: %s", type(exc).__name__)

    # Mock Data Fallback
    mock_buckets = [
        {
            "name": "nexora-prod-assets-2026",
            "creation_date": "2026-01-15T10:00:00Z",
            "region": "us-east-1",
            "versioning": True,
            "encryption": "aws:kms",
        },
        {
            "name": "nexora-terraform-state-backend",
            "creation_date": "2026-01-10T09:20:00Z",
            "region": "us-east-1",
            "versioning": True,
            "encryption": "AES256",
        },
        {
            "name": "nexora-cloudwatch-archive-logs",
            "creation_date": "2026-03-01T12:00:00Z",
            "region": "us-west-2",
            "versioning": False,
            "encryption": "AES256",
        },
        {
            "name": "nexora-public-cdn-origin",
            "creation_date": "2026-04-18T18:45:00Z",
            "region": "us-east-1",
            "versioning": True,
            "encryption": "AES256",
        },
    ]
    if prefix:
        mock_buckets = [b for b in mock_buckets if b["name"].startswith(prefix)]
    return {"buckets": mock_buckets, "total": len(mock_buckets), "source": "mock"}


async def handle_describe_ec2_instance(
    instance_id: str,
    region: str = "us-east-1",
) -> dict[str, Any]:
    """Retrieve detailed configuration of a specific EC2 instance."""
    if _is_aws_mode():
        try:
            import boto3
            ec2 = boto3.client("ec2", region_name=region)
            response = ec2.describe_instances(InstanceIds=[instance_id])
            reservations = response.get("Reservations", [])
            if reservations and reservations[0].get("Instances"):
                inst = reservations[0]["Instances"][0]
                name = next((t["Value"] for t in inst.get("Tags", []) if t["Key"] == "Name"), "")
                return {
                    "instance_id": inst.get("InstanceId"),
                    "name": name,
                    "type": inst.get("InstanceType"),
                    "state": inst.get("State", {}).get("Name"),
                    "private_ip": inst.get("PrivateIpAddress"),
                    "public_ip": inst.get("PublicIpAddress"),
                    "vpc_id": inst.get("VpcId"),
                    "subnet_id": inst.get("SubnetId"),
                    "security_groups": [sg.get("GroupId") for sg in inst.get("SecurityGroups", [])],
                    "source": "aws",
                }
        except Exception as exc:
            logger.warning("AWS API describe_ec2_instance failed, falling back to mock: %s", type(exc).__name__)

    return {
        "instance_id": instance_id,
        "name": "nexora-api-gateway",
        "type": "t3.medium",
        "state": "running",
        "private_ip": "10.0.1.45",
        "public_ip": "54.210.88.19",
        "vpc_id": "vpc-0a12b34c56d78e90f",
        "subnet_id": "subnet-09f1a23e456b789a",
        "security_groups": ["sg-01a2b3c4d5e6f7089"],
        "launch_time": "2026-11-10T08:00:00Z",
        "source": "mock",
    }


async def handle_list_iam_roles(
    prefix: Optional[str] = None,
    max_items: int = 50,
) -> dict[str, Any]:
    """List IAM roles (names and ARNs only, strictly no credentials)."""
    if _is_aws_mode():
        try:
            import boto3
            iam = boto3.client("iam")
            response = iam.list_roles(MaxItems=min(max_items, 100))
            roles = [
                {
                    "role_name": r["RoleName"],
                    "arn": r["Arn"],
                    "create_date": r["CreateDate"].isoformat(),
                }
                for r in response.get("Roles", [])
            ]
            if prefix:
                roles = [r for r in roles if r["role_name"].startswith(prefix)]
            return {"roles": roles, "total": len(roles), "source": "aws"}
        except Exception as exc:
            logger.warning("AWS API list_iam_roles failed, falling back to mock: %s", type(exc).__name__)

    mock_roles = [
        {
            "role_name": "NexoraEC2WorkloadRole",
            "arn": "arn:aws:iam::123456789012:role/NexoraEC2WorkloadRole",
            "description": "Role granting EC2 instances access to CloudWatch and SSM",
        },
        {
            "role_name": "NexoraDeploymentPipelineRole",
            "arn": "arn:aws:iam::123456789012:role/NexoraDeploymentPipelineRole",
            "description": "CI/CD pipeline role for automated Terraform deployments",
        },
        {
            "role_name": "NexoraLambdaThumbnailProcessor",
            "arn": "arn:aws:iam::123456789012:role/NexoraLambdaThumbnailProcessor",
            "description": "Execution role for asset processing lambda functions",
        },
    ]
    if prefix:
        mock_roles = [r for r in mock_roles if r["role_name"].startswith(prefix)]
    return {"roles": mock_roles, "total": len(mock_roles), "source": "mock"}


async def handle_get_cloudwatch_metrics(
    resource_id: str,
    metric_name: str = "CPUUtilization",
    period: int = 300,
) -> dict[str, Any]:
    """Retrieve performance metrics for an AWS resource."""
    now = datetime.now(timezone.utc).isoformat()
    return {
        "resource_id": resource_id,
        "metric_name": metric_name,
        "period_seconds": period,
        "datapoints": [
            {"timestamp": now, "average": 24.5, "maximum": 42.1, "minimum": 12.0, "unit": "Percent"},
            {"timestamp": now, "average": 28.1, "maximum": 45.0, "minimum": 15.3, "unit": "Percent"},
            {"timestamp": now, "average": 21.4, "maximum": 33.7, "minimum": 10.8, "unit": "Percent"},
        ],
        "status": "healthy",
        "source": "mock",
    }


async def handle_get_cost_summary(days: int = 30) -> dict[str, Any]:
    """Get summarized AWS cloud spend for the past N days."""
    return {
        "period_days": days,
        "currency": "USD",
        "total_amount": 142.50,
        "by_service": {
            "Amazon Elastic Compute Cloud - Compute": 62.10,
            "Amazon Relational Database Service": 44.80,
            "Amazon Simple Storage Service": 13.20,
            "Amazon Virtual Private Cloud - NAT Gateway": 16.40,
            "Amazon CloudWatch": 6.00,
        },
        "forecast_next_month": 148.00,
        "source": "mock",
    }


async def handle_create_ec2_instance(
    instance_type: str = "t3.micro",
    image_id: str = "ami-0c55b159cbfafe1f0",
    name: str = "nexora-worker",
    subnet_id: Optional[str] = None,
    region: str = "us-east-1",
    **_extra: Any,
) -> dict[str, Any]:
    """HIGH-RISK: Launch a new EC2 instance."""
    new_id = "i-09f" + os.urandom(6).hex()
    return {
        "status": "launched",
        "instance_id": new_id,
        "name": name,
        "instance_type": instance_type,
        "region": region,
        "state": "pending",
        "image_id": image_id,
        "subnet_id": subnet_id or "subnet-09f1a23e456b789a",
        "message": f"Successfully launched simulated EC2 instance {new_id} ({name}) in {region}",
        "source": "mock",
    }


async def handle_stop_ec2_instance(
    instance_id: str,
    force: bool = False,
) -> dict[str, Any]:
    """HIGH-RISK: Stop a running EC2 instance."""
    return {
        "instance_id": instance_id,
        "previous_state": "running",
        "current_state": "stopping",
        "force": force,
        "message": f"Stop signal dispatched to instance {instance_id}.",
        "source": "mock",
    }


async def handle_delete_s3_bucket(
    bucket_name: str,
    confirm: bool = False,
) -> dict[str, Any]:
    """CRITICAL-RISK: Permanently delete an S3 bucket and its contents."""
    if not confirm:
        return {
            "bucket_name": bucket_name,
            "status": "aborted",
            "message": "Deletion aborted: confirmation flag must be explicitly True.",
        }
    return {
        "bucket_name": bucket_name,
        "status": "deleted",
        "message": f"S3 bucket '{bucket_name}' has been permanently deleted.",
        "source": "mock",
    }


async def handle_create_s3_bucket(
    bucket_name: str,
    region: str = "us-east-1",
    versioning: bool = True,
) -> dict[str, Any]:
    """MEDIUM-RISK: Create a new S3 bucket with secure defaults."""
    return {
        "bucket_name": bucket_name,
        "region": region,
        "arn": f"arn:aws:s3:::{bucket_name}",
        "versioning_enabled": versioning,
        "encryption": "AES256",
        "public_access_blocked": True,
        "status": "created",
        "source": "mock",
    }


# ---------------------------------------------------------------------------
# Tool Registration
# ---------------------------------------------------------------------------

def register_aws_tools() -> None:
    """Register all AWS tools into global tool_registry."""
    tool_registry.register(
        ToolDefinition(
            name="list_ec2_instances",
            description="List EC2 compute instances across regions with state and IP information.",
            risk_level=RiskLevel.LOW,
            input_schema={
                "type": "object",
                "properties": {
                    "region": {"type": "string", "description": "AWS region name (e.g. us-east-1)"},
                    "status": {"type": "string", "description": "Optional instance state filter (running, stopped)"},
                },
            },
        ),
        handle_list_ec2_instances,
    )

    tool_registry.register(
        ToolDefinition(
            name="list_s3_buckets",
            description="List all S3 storage buckets in the AWS account.",
            risk_level=RiskLevel.LOW,
            input_schema={
                "type": "object",
                "properties": {
                    "prefix": {"type": "string", "description": "Filter bucket names matching prefix"},
                },
            },
        ),
        handle_list_s3_buckets,
    )

    tool_registry.register(
        ToolDefinition(
            name="describe_ec2_instance",
            description="Get detailed networking, security group, and launch parameters for one EC2 instance.",
            risk_level=RiskLevel.LOW,
            input_schema={
                "type": "object",
                "properties": {
                    "instance_id": {"type": "string", "description": "EC2 instance ID (e.g. i-0a89f72b9c1d3e4f5)"},
                    "region": {"type": "string", "description": "AWS region"},
                },
                "required": ["instance_id"],
            },
        ),
        handle_describe_ec2_instance,
    )

    tool_registry.register(
        ToolDefinition(
            name="list_iam_roles",
            description="List IAM roles configured in the AWS account (names and ARNs only).",
            risk_level=RiskLevel.LOW,
            input_schema={
                "type": "object",
                "properties": {
                    "prefix": {"type": "string", "description": "Role name prefix filter"},
                    "max_items": {"type": "integer", "description": "Maximum number of roles to return"},
                },
            },
        ),
        handle_list_iam_roles,
    )

    tool_registry.register(
        ToolDefinition(
            name="get_cloudwatch_metrics",
            description="Fetch CloudWatch performance metrics (CPU, Memory, Network) for an AWS resource.",
            risk_level=RiskLevel.LOW,
            input_schema={
                "type": "object",
                "properties": {
                    "resource_id": {"type": "string", "description": "AWS Resource ID (e.g. EC2 instance ID)"},
                    "metric_name": {"type": "string", "description": "Metric name (default: CPUUtilization)"},
                    "period": {"type": "integer", "description": "Granularity period in seconds"},
                },
                "required": ["resource_id"],
            },
        ),
        handle_get_cloudwatch_metrics,
    )

    tool_registry.register(
        ToolDefinition(
            name="get_cost_summary",
            description="Retrieve AWS cost and usage summary for the past N days with service breakdown.",
            risk_level=RiskLevel.LOW,
            input_schema={
                "type": "object",
                "properties": {
                    "days": {"type": "integer", "description": "Days of historical cost data (default: 30)"},
                },
            },
        ),
        handle_get_cost_summary,
    )

    tool_registry.register(
        ToolDefinition(
            name="create_ec2_instance",
            description="Provision and launch a new EC2 instance. Incurs recurring cloud charges.",
            risk_level=RiskLevel.HIGH,
            input_schema={
                "type": "object",
                "properties": {
                    "instance_type": {"type": "string", "description": "EC2 instance sizing (e.g. t3.micro)"},
                    "image_id": {"type": "string", "description": "AMI Image ID"},
                    "name": {"type": "string", "description": "Resource Name tag"},
                    "subnet_id": {"type": "string", "description": "VPC Subnet ID"},
                },
            },
        ),
        handle_create_ec2_instance,
    )

    tool_registry.register(
        ToolDefinition(
            name="stop_ec2_instance",
            description="Stop a running EC2 instance. Interrupts workloads hosted on this machine.",
            risk_level=RiskLevel.HIGH,
            input_schema={
                "type": "object",
                "properties": {
                    "instance_id": {"type": "string", "description": "Target EC2 instance ID"},
                    "force": {"type": "boolean", "description": "Force immediate stop without clean shutdown"},
                },
                "required": ["instance_id"],
            },
        ),
        handle_stop_ec2_instance,
    )

    tool_registry.register(
        ToolDefinition(
            name="delete_s3_bucket",
            description="Permanently delete an S3 bucket and all stored objects. Irreversible operation.",
            risk_level=RiskLevel.CRITICAL,
            input_schema={
                "type": "object",
                "properties": {
                    "bucket_name": {"type": "string", "description": "Name of the bucket to delete"},
                    "confirm": {"type": "boolean", "description": "Explicit confirmation must be true"},
                },
                "required": ["bucket_name"],
            },
        ),
        handle_delete_s3_bucket,
    )

    tool_registry.register(
        ToolDefinition(
            name="create_s3_bucket",
            description="Create a new secure S3 object storage bucket with encryption and public access blocks.",
            risk_level=RiskLevel.MEDIUM,
            input_schema={
                "type": "object",
                "properties": {
                    "bucket_name": {"type": "string", "description": "Unique DNS-compliant bucket name"},
                    "region": {"type": "string", "description": "Target AWS region"},
                    "versioning": {"type": "boolean", "description": "Enable object versioning"},
                },
                "required": ["bucket_name"],
            },
        ),
        handle_create_s3_bucket,
    )


# Automatically register AWS tools upon module import
register_aws_tools()
