"""Schemas for cloud resource management and synchronization."""

from datetime import datetime
import json
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResourceResponse(BaseModel):
    """Cloud resource representation."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    provider: str
    resource_type: str
    resource_id: str
    name: str
    region: str
    status: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    cost_per_month: Optional[float] = None
    last_synced_at: datetime
    created_at: datetime

    @field_validator("metadata", mode="before")
    @classmethod
    def parse_metadata(cls, v: Any) -> Dict[str, Any]:
        """Parse metadata JSON string if raw DB column is provided."""
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return {}
        if isinstance(v, dict):
            return v
        return {}


class ResourceFilter(BaseModel):
    """Filter parameters for querying cloud resources."""

    resource_type: Optional[str] = None
    status: Optional[str] = None
    region: Optional[str] = None


class SyncRequest(BaseModel):
    """Payload to trigger resource discovery / synchronization."""

    force: bool = False


class SyncResponse(BaseModel):
    """Response returned upon completing resource synchronization."""

    status: str
    provider: str
    resources_synced: int
    synced_at: datetime
    message: str


class ResourceCreateRequest(BaseModel):
    """Payload to simulate provisioning a new cloud resource in demo mode."""

    name: str = Field(..., min_length=2, max_length=120)
    resource_type: str = Field(default="ec2", description="ec2 | s3 | rds | iam_role | lambda")
    region: str = Field(default="us-east-1")
    status: str = Field(default="running")
    cost_per_month: Optional[float] = Field(default=None, ge=0.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ResourceUpdateRequest(BaseModel):
    """Payload to simulate updating status or metadata of a cloud resource."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    status: Optional[str] = Field(default=None)
    region: Optional[str] = Field(default=None)
    cost_per_month: Optional[float] = Field(default=None, ge=0.0)
    metadata: Optional[Dict[str, Any]] = None
