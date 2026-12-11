"""Abstract base class for cloud infrastructure providers in NEXORA."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class CloudProvider(ABC):
    """Abstract interface defining operations required for all NEXORA cloud providers."""

    provider_name: str
    is_mock: bool

    @abstractmethod
    async def list_ec2_instances(self, region: str = "us-east-1") -> list[dict[str, Any]]:
        """List EC2 instances across the specified region."""
        ...

    @abstractmethod
    async def list_s3_buckets(self) -> list[dict[str, Any]]:
        """List all S3 buckets in the cloud account."""
        ...

    @abstractmethod
    async def describe_instance(self, instance_id: str) -> dict[str, Any]:
        """Get detailed configuration and state for a single EC2 instance."""
        ...

    @abstractmethod
    async def list_iam_roles(self) -> list[dict[str, Any]]:
        """List IAM roles defined in the account."""
        ...

    @abstractmethod
    async def get_cost_summary(self, days: int = 30) -> dict[str, Any]:
        """Retrieve aggregated cost summary and service breakdown for the specified days."""
        ...

    @abstractmethod
    async def get_resource_metrics(
        self, resource_id: str, metric_name: str, hours: int = 24
    ) -> list[dict[str, Any]]:
        """Retrieve metric datapoints for a resource over the specified hours."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Verify connectivity and credentials for the cloud provider."""
        ...
