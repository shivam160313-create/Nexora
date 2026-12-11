"""Real AWS Cloud Provider implementing async boto3 wrappers with strict credential isolation."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import logging
from typing import Any, Callable, Dict, List, Optional, TypeVar

from .base import CloudProvider

logger = logging.getLogger("nexora.cloud.aws")

T = TypeVar("T")


class AWSCloudProvider(CloudProvider):
    """Production AWS provider executing boto3 operations inside async threadpool executors."""

    provider_name: str = "aws"
    is_mock: bool = False

    def __init__(
        self,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        region_name: str = "us-east-1",
    ) -> None:
        self.region_name = region_name
        self._aws_access_key_id = aws_access_key_id
        self._aws_secret_access_key = aws_secret_access_key

    def _get_boto3_session(self) -> Any:
        """Create a fresh boto3 session without logging secrets."""
        try:
            import boto3
        except ImportError as err:
            raise RuntimeError("boto3 package is not installed. Install requirements.") from err

        if self._aws_access_key_id and self._aws_secret_access_key:
            return boto3.Session(
                aws_access_key_id=self._aws_access_key_id,
                aws_secret_access_key=self._aws_secret_access_key,
                region_name=self.region_name,
            )
        return boto3.Session(region_name=self.region_name)

    async def _run_in_executor(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Execute synchronous boto3 calls in an asyncio threadpool executor."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, lambda: func(*args, **kwargs))

    async def list_ec2_instances(self, region: str = "us-east-1") -> list[dict[str, Any]]:
        """List EC2 instances across the given region."""
        def _call() -> list[dict[str, Any]]:
            session = self._get_boto3_session()
            ec2 = session.client("ec2", region_name=region)
            paginator = ec2.get_paginator("describe_instances")
            instances: list[dict[str, Any]] = []

            for page in paginator.paginate():
                for reservation in page.get("Reservations", []):
                    for inst in reservation.get("Instances", []):
                        instance_id = inst.get("InstanceId", "")
                        state_obj = inst.get("State", {})
                        state = state_obj.get("Name", "unknown")
                        tags = {t.get("Key", ""): t.get("Value", "") for t in inst.get("Tags", [])}
                        name = tags.get("Name", instance_id)

                        instances.append({
                            "instance_id": instance_id,
                            "name": name,
                            "instance_type": inst.get("InstanceType", ""),
                            "region": region,
                            "availability_zone": inst.get("Placement", {}).get("AvailabilityZone", ""),
                            "state": state,
                            "state_code": state_obj.get("Code", 0),
                            "public_ip": inst.get("PublicIpAddress"),
                            "private_ip": inst.get("PrivateIpAddress"),
                            "launch_time": inst.get("LaunchTime").isoformat() if inst.get("LaunchTime") else None,
                            "vpc_id": inst.get("VpcId"),
                            "subnet_id": inst.get("SubnetId"),
                            "security_groups": inst.get("SecurityGroups", []),
                            "tags": tags,
                        })
            return instances

        try:
            return await self._run_in_executor(_call)
        except Exception as exc:
            logger.error("Failed to list EC2 instances: %s", type(exc).__name__)
            raise RuntimeError("Unable to retrieve EC2 instances from AWS") from exc

    async def list_s3_buckets(self) -> list[dict[str, Any]]:
        """List all S3 buckets in the AWS account."""
        def _call() -> list[dict[str, Any]]:
            session = self._get_boto3_session()
            s3 = session.client("s3")
            response = s3.list_buckets()
            buckets: list[dict[str, Any]] = []

            for b in response.get("Buckets", []):
                bucket_name = b.get("Name", "")
                created_at = b.get("CreationDate").isoformat() if b.get("CreationDate") else None

                # Query bucket location and encryption if accessible
                region = "us-east-1"
                try:
                    loc = s3.get_bucket_location(Bucket=bucket_name)
                    region = loc.get("LocationConstraint") or "us-east-1"
                except Exception:
                    pass

                encryption_enabled = False
                try:
                    enc = s3.get_bucket_encryption(Bucket=bucket_name)
                    if enc.get("ServerSideEncryptionConfiguration"):
                        encryption_enabled = True
                except Exception:
                    pass

                versioning_enabled = False
                try:
                    ver = s3.get_bucket_versioning(Bucket=bucket_name)
                    versioning_enabled = ver.get("Status") == "Enabled"
                except Exception:
                    pass

                public_blocked = True
                try:
                    pab = s3.get_public_access_block(Bucket=bucket_name)
                    conf = pab.get("PublicAccessBlockConfiguration", {})
                    public_blocked = bool(
                        conf.get("BlockPublicAcls")
                        and conf.get("IgnorePublicAcls")
                        and conf.get("BlockPublicPolicy")
                        and conf.get("RestrictPublicBuckets")
                    )
                except Exception:
                    public_blocked = False

                buckets.append({
                    "bucket_name": bucket_name,
                    "region": region,
                    "created_at": created_at,
                    "encryption_enabled": encryption_enabled,
                    "versioning_enabled": versioning_enabled,
                    "public_access_blocked": public_blocked,
                })
            return buckets

        try:
            return await self._run_in_executor(_call)
        except Exception as exc:
            logger.error("Failed to list S3 buckets: %s", type(exc).__name__)
            raise RuntimeError("Unable to retrieve S3 buckets from AWS") from exc

    async def describe_instance(self, instance_id: str) -> dict[str, Any]:
        """Describe a specific EC2 instance."""
        def _call() -> dict[str, Any]:
            session = self._get_boto3_session()
            ec2 = session.client("ec2", region_name=self.region_name)
            response = ec2.describe_instances(InstanceIds=[instance_id])
            reservations = response.get("Reservations", [])
            if not reservations or not reservations[0].get("Instances"):
                raise ValueError(f"Instance '{instance_id}' not found")

            inst = reservations[0]["Instances"][0]
            tags = {t.get("Key", ""): t.get("Value", "") for t in inst.get("Tags", [])}
            return {
                "instance_id": inst.get("InstanceId", instance_id),
                "name": tags.get("Name", instance_id),
                "instance_type": inst.get("InstanceType", ""),
                "region": self.region_name,
                "availability_zone": inst.get("Placement", {}).get("AvailabilityZone", ""),
                "state": inst.get("State", {}).get("Name", "unknown"),
                "state_code": inst.get("State", {}).get("Code", 0),
                "public_ip": inst.get("PublicIpAddress"),
                "private_ip": inst.get("PrivateIpAddress"),
                "launch_time": inst.get("LaunchTime").isoformat() if inst.get("LaunchTime") else None,
                "vpc_id": inst.get("VpcId"),
                "subnet_id": inst.get("SubnetId"),
                "security_groups": inst.get("SecurityGroups", []),
                "tags": tags,
            }

        try:
            return await self._run_in_executor(_call)
        except Exception as exc:
            logger.error("Failed to describe EC2 instance %s: %s", instance_id, type(exc).__name__)
            raise RuntimeError(f"Unable to describe EC2 instance '{instance_id}'") from exc

    async def list_iam_roles(self) -> list[dict[str, Any]]:
        """List IAM roles defined in the AWS account."""
        def _call() -> list[dict[str, Any]]:
            session = self._get_boto3_session()
            iam = session.client("iam")
            paginator = iam.get_paginator("list_roles")
            roles: list[dict[str, Any]] = []

            for page in paginator.paginate():
                for role in page.get("Roles", []):
                    role_name = role.get("RoleName", "")
                    create_date = role.get("CreateDate").isoformat() if role.get("CreateDate") else None

                    roles.append({
                        "role_name": role_name,
                        "arn": role.get("Arn", ""),
                        "create_date": create_date,
                        "trust_policy": role.get("AssumeRolePolicyDocument"),
                        "description": role.get("Description", ""),
                    })
            return roles

        try:
            return await self._run_in_executor(_call)
        except Exception as exc:
            logger.error("Failed to list IAM roles: %s", type(exc).__name__)
            raise RuntimeError("Unable to retrieve IAM roles from AWS") from exc

    async def get_cost_summary(self, days: int = 30) -> dict[str, Any]:
        """Query AWS Cost Explorer for service-level cost summary."""
        def _call() -> dict[str, Any]:
            session = self._get_boto3_session()
            ce = session.client("ce", region_name="us-east-1")
            end_date = datetime.now(timezone.utc).date()
            start_date = end_date - timedelta(days=days)

            response = ce.get_cost_and_usage(
                TimePeriod={
                    "Start": start_date.strftime("%Y-%m-%d"),
                    "End": end_date.strftime("%Y-%m-%d"),
                },
                Granularity="MONTHLY",
                Metrics=["UnblendedCost"],
                GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
            )

            services: dict[str, float] = {}
            total = 0.0

            for group in response.get("ResultsByTime", [{}])[-1].get("Groups", []):
                service_name = group.get("Keys", ["Unknown"])[0]
                amount = float(group.get("Metrics", {}).get("UnblendedCost", {}).get("Amount", 0.0))
                if amount > 0.01:
                    services[service_name] = round(amount, 2)
                    total += amount

            return {
                "period": f"Last {days} Days",
                "currency": "USD",
                "services": services,
                "total": round(total, 2),
            }

        try:
            return await self._run_in_executor(_call)
        except Exception as exc:
            logger.warning("Cost Explorer query failed: %s. Using default zero summary.", type(exc).__name__)
            return {
                "period": f"Last {days} Days",
                "currency": "USD",
                "services": {},
                "total": 0.0,
                "error": "Cost Explorer permission or data unavailable",
            }

    async def get_resource_metrics(
        self, resource_id: str, metric_name: str = "CPUUtilization", hours: int = 24
    ) -> list[dict[str, Any]]:
        """Query AWS CloudWatch for metric datapoints over the specified hours."""
        def _call() -> list[dict[str, Any]]:
            session = self._get_boto3_session()
            cw = session.client("cloudwatch", region_name=self.region_name)
            end_time = datetime.now(timezone.utc)
            start_time = end_time - timedelta(hours=hours)

            response = cw.get_metric_statistics(
                Namespace="AWS/EC2",
                MetricName=metric_name,
                Dimensions=[{"Name": "InstanceId", "Value": resource_id}],
                StartTime=start_time,
                EndTime=end_time,
                Period=3600,
                Statistics=["Average", "Maximum", "Minimum", "SampleCount"],
            )

            datapoints = sorted(
                response.get("Datapoints", []),
                key=lambda x: x.get("Timestamp", datetime.min),
            )

            return [
                {
                    "timestamp": dp["Timestamp"].isoformat() if dp.get("Timestamp") else "",
                    "metric_name": metric_name,
                    "average": round(dp.get("Average", 0.0), 2),
                    "maximum": round(dp.get("Maximum", 0.0), 2),
                    "minimum": round(dp.get("Minimum", 0.0), 2),
                    "sample_count": dp.get("SampleCount", 0),
                    "unit": dp.get("Unit", "Percent"),
                }
                for dp in datapoints
            ]

        try:
            return await self._run_in_executor(_call)
        except Exception as exc:
            logger.warning("CloudWatch metrics query failed for %s: %s", resource_id, type(exc).__name__)
            return []

    async def health_check(self) -> bool:
        """Verify AWS credentials by invoking STS GetCallerIdentity."""
        def _call() -> bool:
            session = self._get_boto3_session()
            sts = session.client("sts")
            identity = sts.get_caller_identity()
            return bool(identity.get("Account"))

        try:
            return await self._run_in_executor(_call)
        except Exception as exc:
            logger.warning("AWS provider health check failed: %s", type(exc).__name__)
            return False
