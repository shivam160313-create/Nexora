"""Cloud resource model tracking discovered and managed infrastructure."""

from datetime import datetime, timezone
from typing import Optional
import uuid

from sqlalchemy import Column, DateTime, Float, String, Text
from sqlalchemy.orm import Mapped

from ..database import Base


def generate_uuid() -> str:
    """Generate a UUID4 string."""
    return str(uuid.uuid4())


def utc_now() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


class CloudResource(Base):
    """Discovered or managed cloud resource entity."""

    __tablename__ = "cloud_resources"

    id: Mapped[str] = Column(String(64), primary_key=True, default=generate_uuid)
    provider: Mapped[str] = Column(
        String(30), nullable=False, default="mock"
    )  # "aws" | "mock"
    resource_type: Mapped[str] = Column(
        String(50), nullable=False, index=True
    )  # "ec2" | "s3" | "iam_role" etc
    resource_id: Mapped[str] = Column(String(128), nullable=False, index=True)
    name: Mapped[str] = Column(String(255), nullable=False)
    region: Mapped[str] = Column(String(50), nullable=False, default="us-east-1")
    status: Mapped[str] = Column(String(50), nullable=False, default="active")
    metadata_json: Mapped[str] = Column(
        Text, nullable=False, default="{}"
    )  # JSON metadata
    cost_per_month: Mapped[Optional[float]] = Column(Float, nullable=True)
    last_synced_at: Mapped[datetime] = Column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    created_at: Mapped[datetime] = Column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
