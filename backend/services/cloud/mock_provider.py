"""Mock AWS Cloud Provider supplying realistic enterprise infrastructure telemetry and resources."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
from typing import Any, Dict, List, Optional

from .base import CloudProvider


class MockCloudProvider(CloudProvider):
    """Full-featured mock AWS provider with realistic sample data for local development."""

    provider_name: str = "mock_aws"
    is_mock: bool = True

    def __init__(self) -> None:
        self._instances: list[dict[str, Any]] = [
            {
                "instance_id": "i-0a1b2c3d4e5f",
                "name": "web-server-prod",
                "instance_type": "t3.medium",
                "region": "us-east-1",
                "availability_zone": "us-east-1a",
                "state": "running",
                "state_code": 16,
                "public_ip": "54.210.12.34",
                "private_ip": "10.0.1.15",
                "monthly_cost": 33.41,
                "launch_time": "2024-01-15T08:30:00Z",
                "vpc_id": "vpc-01a2b3c4d5e6f7g8h",
                "subnet_id": "subnet-01122334455667788",
                "security_groups": [{"GroupId": "sg-0123456789abcdef0", "GroupName": "web-prod-sg"}],
                "tags": {
                    "Name": "web-server-prod",
                    "Environment": "production",
                    "Project": "nexora",
                    "Owner": "devops-team",
                },
            },
            {
                "instance_id": "i-0f1e2d3c4b5a",
                "name": "api-server-prod",
                "instance_type": "t3.small",
                "region": "us-east-1",
                "availability_zone": "us-east-1b",
                "state": "running",
                "state_code": 16,
                "public_ip": "54.210.45.67",
                "private_ip": "10.0.2.22",
                "monthly_cost": 16.79,
                "launch_time": "2024-01-18T10:15:00Z",
                "vpc_id": "vpc-01a2b3c4d5e6f7g8h",
                "subnet_id": "subnet-02233445566778899",
                "security_groups": [{"GroupId": "sg-0123456789abcdef1", "GroupName": "api-prod-sg"}],
                "tags": {
                    "Name": "api-server-prod",
                    "Environment": "production",
                    "Project": "nexora",
                    "Owner": "api-team",
                },
            },
            {
                "instance_id": "i-0b2c3d4e5f6a",
                "name": "dev-instance",
                "instance_type": "t2.micro",
                "region": "us-east-1",
                "availability_zone": "us-east-1a",
                "state": "stopped",
                "state_code": 80,
                "public_ip": None,
                "private_ip": "10.0.1.88",
                "monthly_cost": 0.00,
                "launch_time": "2024-02-01T14:00:00Z",
                "vpc_id": "vpc-01a2b3c4d5e6f7g8h",
                "subnet_id": "subnet-01122334455667788",
                "security_groups": [{"GroupId": "sg-0123456789abcdef2", "GroupName": "dev-sandbox-sg"}],
                "tags": {
                    "Name": "dev-instance",
                    "Environment": "development",
                    "Project": "nexora",
                    "Owner": "intern",
                },
            },
            {
                "instance_id": "i-0c3d4e5f6a7b",
                "name": "db-server-prod",
                "instance_type": "t3.large",
                "region": "us-east-1",
                "availability_zone": "us-east-1c",
                "state": "running",
                "state_code": 16,
                "public_ip": None,
                "private_ip": "10.0.3.10",
                "monthly_cost": 66.82,
                "launch_time": "2023-12-10T06:00:00Z",
                "vpc_id": "vpc-01a2b3c4d5e6f7g8h",
                "subnet_id": "subnet-03344556677889900",
                "security_groups": [{"GroupId": "sg-0123456789abcdef3", "GroupName": "db-prod-sg"}],
                "tags": {
                    "Name": "db-server-prod",
                    "Environment": "production",
                    "Project": "nexora",
                    "Owner": "dba-team",
                },
            },
            {
                "instance_id": "i-0d4e5f6a7b8c",
                "name": "staging-server",
                "instance_type": "t3.micro",
                "region": "us-east-1",
                "availability_zone": "us-east-1b",
                "state": "stopped",
                "state_code": 80,
                "public_ip": None,
                "private_ip": "10.0.2.99",
                "monthly_cost": 0.00,
                "launch_time": "2024-02-10T11:45:00Z",
                "vpc_id": "vpc-01a2b3c4d5e6f7g8h",
                "subnet_id": "subnet-02233445566778899",
                "security_groups": [{"GroupId": "sg-0123456789abcdef4", "GroupName": "staging-sg"}],
                "tags": {
                    "Name": "staging-server",
                    "Environment": "staging",
                    "Project": "nexora",
                    "Owner": "qa-team",
                },
            },
        ]

        self._s3_buckets: list[dict[str, Any]] = [
            {
                "bucket_name": "nexora-prod-assets",
                "region": "us-east-1",
                "size_gb": 45.2,
                "size_bytes": int(45.2 * 1024 * 1024 * 1024),
                "public_access_blocked": True,
                "versioning_enabled": True,
                "encryption_enabled": True,
                "encryption_type": "AES256",
                "created_at": "2023-11-10T12:00:00Z",
                "lifecycle_policy_active": False,
                "monthly_cost": 1.04,
            },
            {
                "bucket_name": "nexora-logs-archive",
                "region": "us-east-1",
                "size_gb": 128.7,
                "size_bytes": int(128.7 * 1024 * 1024 * 1024),
                "public_access_blocked": True,
                "versioning_enabled": False,
                "encryption_enabled": True,
                "encryption_type": "aws:kms",
                "created_at": "2023-10-01T09:15:00Z",
                "lifecycle_policy_active": True,
                "monthly_cost": 2.96,
            },
            {
                "bucket_name": "nexora-terraform-state",
                "region": "us-east-1",
                "size_gb": 0.002,
                "size_mb": 2.1,
                "size_bytes": 2202009,
                "public_access_blocked": True,
                "versioning_enabled": True,
                "encryption_enabled": True,
                "encryption_type": "aws:kms",
                "created_at": "2023-09-01T00:00:00Z",
                "lifecycle_policy_active": False,
                "monthly_cost": 0.01,
            },
            {
                "bucket_name": "nexora-dev-uploads",
                "region": "us-east-1",
                "size_gb": 8.9,
                "size_bytes": int(8.9 * 1024 * 1024 * 1024),
                "public_access_blocked": True,
                "versioning_enabled": False,
                "encryption_enabled": True,
                "encryption_type": "AES256",
                "created_at": "2024-02-14T15:20:00Z",
                "lifecycle_policy_active": False,
                "monthly_cost": 0.20,
            },
            {
                "bucket_name": "nexora-backup-20241201",
                "region": "us-east-1",
                "size_gb": 234.5,
                "size_bytes": int(234.5 * 1024 * 1024 * 1024),
                "public_access_blocked": True,
                "versioning_enabled": False,
                "encryption_enabled": True,
                "encryption_type": "AES256",
                "created_at": "2024-12-01T04:00:00Z",
                "lifecycle_policy_active": True,
                "archived": True,
                "storage_class": "GLACIER",
                "monthly_cost": 0.94,
            },
        ]

        self._iam_roles: list[dict[str, Any]] = [
            {
                "role_name": "NexoraEC2Role",
                "arn": "arn:aws:iam::123456789012:role/NexoraEC2Role",
                "create_date": "2023-11-10T11:00:00Z",
                "trust_policy": {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Principal": {"Service": "ec2.amazonaws.com"},
                            "Action": "sts:AssumeRole",
                        }
                    ],
                },
                "attached_policies": [
                    {"name": "AmazonS3ReadOnlyAccess", "arn": "arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess"},
                    {"name": "CloudWatchAgentServerPolicy", "arn": "arn:aws:iam::aws:policy/CloudWatchAgentServerPolicy"},
                ],
            },
            {
                "role_name": "NexoraLambdaRole",
                "arn": "arn:aws:iam::123456789012:role/NexoraLambdaRole",
                "create_date": "2023-12-05T14:30:00Z",
                "trust_policy": {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Principal": {"Service": "lambda.amazonaws.com"},
                            "Action": "sts:AssumeRole",
                        }
                    ],
                },
                "attached_policies": [
                    {"name": "AWSLambdaBasicExecutionRole", "arn": "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"},
                    {"name": "AmazonDynamoDBReadOnlyAccess", "arn": "arn:aws:iam::aws:policy/AmazonDynamoDBReadOnlyAccess"},
                ],
            },
            {
                "role_name": "NexoraDeploymentRole",
                "arn": "arn:aws:iam::123456789012:role/NexoraDeploymentRole",
                "create_date": "2023-12-20T16:45:00Z",
                "trust_policy": {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Principal": {"Service": "codedeploy.amazonaws.com"},
                            "Action": "sts:AssumeRole",
                        }
                    ],
                },
                "attached_policies": [
                    {"name": "AWSCodeDeployRole", "arn": "arn:aws:iam::aws:policy/service-role/AWSCodeDeployRole"},
                ],
            },
            {
                "role_name": "NexoraReadOnlyRole",
                "arn": "arn:aws:iam::123456789012:role/NexoraReadOnlyRole",
                "create_date": "2024-01-08T09:10:00Z",
                "trust_policy": {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Principal": {"AWS": "arn:aws:iam::987654321098:root"},
                            "Action": "sts:AssumeRole",
                        }
                    ],
                },
                "attached_policies": [
                    {"name": "ReadOnlyAccess", "arn": "arn:aws:iam::aws:policy/ReadOnlyAccess"},
                ],
            },
        ]

        self._cost_data: dict[str, Any] = {
            "period": "Last 30 Days",
            "currency": "USD",
            "services": {
                "EC2": 117.02,
                "S3": 12.45,
                "RDS": 45.60,
                "CloudWatch": 8.23,
                "Data Transfer": 23.11,
            },
            "total": 206.41,
        }

        self._security_findings: list[dict[str, Any]] = [
            {
                "id": "SEC-001",
                "check_id": "CKV_AWS_54",
                "title": "S3 buckets without MFA delete",
                "severity": "MEDIUM",
                "resource_type": "s3_bucket",
                "resource_id": "nexora-prod-assets",
                "category": "Data Protection",
                "description": "Bucket nexora-prod-assets does not have MFA Delete enabled to safeguard against accidental or malicious object version deletion.",
                "remediation": "Enable MFA Delete on the S3 bucket via AWS CLI or Terraform.",
                "created_at": "2024-02-15T10:00:00Z",
            },
            {
                "id": "SEC-002",
                "check_id": "CKV_AWS_88",
                "title": "EC2 instances with public IPs",
                "severity": "LOW",
                "resource_type": "ec2_instance",
                "resource_id": "i-0a1b2c3d4e5f",
                "category": "Network Security",
                "description": "Instance web-server-prod (i-0a1b2c3d4e5f) has a directly associated public IP 54.210.12.34 instead of being protected behind an Application Load Balancer.",
                "remediation": "Place instances in private subnets and route ingress traffic through an Application Load Balancer.",
                "created_at": "2024-02-15T10:00:00Z",
            },
            {
                "id": "SEC-003",
                "check_id": "CKV_AWS_60",
                "title": "IAM roles with broad permissions",
                "severity": "HIGH",
                "resource_type": "iam_role",
                "resource_id": "NexoraDeploymentRole",
                "category": "Identity & Access Management",
                "description": "NexoraDeploymentRole contains wildcard actions without resource-level constraints, violating principle of least privilege.",
                "remediation": "Restrict IAM policy actions to specific ARNs and necessary verbs.",
                "created_at": "2024-02-15T10:00:00Z",
            },
            {
                "id": "SEC-004",
                "check_id": "CKV_AWS_3",
                "title": "Unencrypted EBS volumes on dev-instance",
                "severity": "MEDIUM",
                "resource_type": "ebs_volume",
                "resource_id": "vol-0dev123456789abcd",
                "category": "Encryption",
                "description": "Root EBS volume attached to dev-instance (i-0b2c3d4e5f6a) is unencrypted at rest.",
                "remediation": "Enable default AWS KMS encryption for all EBS volumes in the account.",
                "created_at": "2024-02-15T10:00:00Z",
            },
            {
                "id": "SEC-005",
                "check_id": "CKV_AWS_66",
                "title": "CloudWatch log retention < 90 days",
                "severity": "LOW",
                "resource_type": "cloudwatch_log_group",
                "resource_id": "/aws/lambda/nexora-api-sync",
                "category": "Logging & Monitoring",
                "description": "Log group retention period is set to 30 days, which is lower than the recommended 90 days compliance baseline.",
                "remediation": "Update CloudWatch log group retention period to at least 90 days.",
                "created_at": "2024-02-15T10:00:00Z",
            },
        ]

    async def list_ec2_instances(self, region: str = "us-east-1") -> list[dict[str, Any]]:
        """List EC2 instances matching region."""
        return [inst for inst in self._instances if inst["region"] == region]

    async def list_s3_buckets(self) -> list[dict[str, Any]]:
        """List all mock S3 buckets."""
        return list(self._s3_buckets)

    async def describe_instance(self, instance_id: str) -> dict[str, Any]:
        """Describe a specific EC2 instance by ID."""
        for inst in self._instances:
            if inst["instance_id"] == instance_id:
                return dict(inst)
        raise ValueError(f"EC2 Instance '{instance_id}' not found")

    async def list_iam_roles(self) -> list[dict[str, Any]]:
        """List mock IAM roles."""
        return list(self._iam_roles)

    async def get_cost_summary(self, days: int = 30) -> dict[str, Any]:
        """Get cost summary for the specified timeframe."""
        # Scale proportionally if non-30 days requested, default exact matches prompt
        scale = days / 30.0 if days > 0 else 1.0
        services = {
            k: round(v * scale, 2)
            for k, v in self._cost_data["services"].items()
        }
        total = round(sum(services.values()), 2)
        return {
            "period": f"Last {days} Days",
            "currency": "USD",
            "services": services,
            "total": total if days == 30 else total,
            "previous_period_total": 218.70,
            "change_percentage": -5.62,
        }

    async def get_resource_metrics(
        self, resource_id: str, metric_name: str = "CPUUtilization", hours: int = 24
    ) -> list[dict[str, Any]]:
        """Generate realistic 24-hour metric datapoints with steady state load and occasional spikes."""
        now = datetime.now(timezone.utc)
        metrics: list[dict[str, Any]] = []

        # Deterministic base seed derived from resource_id
        seed_offset = sum(ord(c) for c in resource_id) % 10

        for i in range(hours):
            point_time = now - timedelta(hours=(hours - 1 - i))
            hour_of_day = point_time.hour

            # Base steady load between 15% and 30%
            base_load = 18.0 + 8.0 * math.sin((hour_of_day + seed_offset) * math.pi / 12)

            # Introduce realistic periodic spikes (e.g. around 14:00 and 20:00 UTC)
            if hour_of_day in (14, 15):
                load = min(92.5, base_load + 58.0 + (i % 3) * 2.5)
            elif hour_of_day in (20, 21):
                load = min(88.0, base_load + 47.0 + (i % 2) * 3.1)
            else:
                load = max(8.5, min(38.0, base_load + ((i * 7) % 5) - 2.0))

            metrics.append({
                "timestamp": point_time.isoformat(),
                "metric_name": metric_name,
                "average": round(load, 2),
                "maximum": round(min(100.0, load * 1.15), 2),
                "minimum": round(max(0.0, load * 0.85), 2),
                "sample_count": 60,
                "unit": "Percent" if "CPU" in metric_name or "Utilization" in metric_name else "Bytes",
            })

        return metrics

    async def get_security_findings(self) -> list[dict[str, Any]]:
        """Return mock security findings matching Checkov benchmark scans."""
        return list(self._security_findings)

    async def get_cost_trends(self, months: int = 6) -> list[dict[str, Any]]:
        """Return 6-month historical cost trends."""
        trend_data = [
            {"month": "2024-05", "total": 182.40, "ec2": 105.10, "s3": 11.20, "rds": 42.00, "other": 24.10},
            {"month": "2024-06", "total": 194.85, "ec2": 112.30, "s3": 11.85, "rds": 43.50, "other": 27.20},
            {"month": "2024-07", "total": 215.10, "ec2": 124.00, "s3": 12.10, "rds": 45.00, "other": 34.00},
            {"month": "2024-08", "total": 224.50, "ec2": 130.20, "s3": 12.30, "rds": 46.00, "other": 36.00},
            {"month": "2024-09", "total": 218.70, "ec2": 125.10, "s3": 12.40, "rds": 45.80, "other": 35.40},
            {"month": "2024-10", "total": 206.41, "ec2": 117.02, "s3": 12.45, "rds": 45.60, "other": 31.34},
        ]
        return trend_data[-months:]

    async def health_check(self) -> bool:
        """Mock health check is always operational."""
        return True
