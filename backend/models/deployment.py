"""Deployment model tracking infrastructure deployments and Terraform executions."""

from datetime import datetime, timezone
from typing import Optional
import uuid

from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.orm import Mapped

from ..database import Base


def generate_uuid() -> str:
    """Generate a UUID4 string."""
    return str(uuid.uuid4())


def utc_now() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


class Deployment(Base):
    """Deployment record for infrastructure provisioning workflows."""

    __tablename__ = "deployments"

    id: Mapped[str] = Column(String(36), primary_key=True, default=generate_uuid)
    name: Mapped[str] = Column(String(255), nullable=False)
    description: Mapped[str] = Column(Text, nullable=False, default="")
    provider: Mapped[str] = Column(String(30), nullable=False, default="aws")
    region: Mapped[str] = Column(String(50), nullable=False, default="us-east-1")
    status: Mapped[str] = Column(
        String(30), nullable=False, default="pending"
    )  # "pending" | "running" | "success" | "failed" | "rolled_back"
    terraform_plan: Mapped[Optional[str]] = Column(Text, nullable=True)
    terraform_config: Mapped[Optional[str]] = Column(Text, nullable=True)
    initiated_by: Mapped[str] = Column(String(100), nullable=False, default="user")
    approved_at: Mapped[Optional[datetime]] = Column(
        DateTime(timezone=True), nullable=True
    )
    started_at: Mapped[Optional[datetime]] = Column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = Column(
        DateTime(timezone=True), nullable=True
    )
    error_message: Mapped[Optional[str]] = Column(Text, nullable=True)
    created_at: Mapped[datetime] = Column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
