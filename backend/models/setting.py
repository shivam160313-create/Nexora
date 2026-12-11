"""AppSetting model for storing dynamic runtime settings and preferences."""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.orm import Mapped

from ..database import Base


def utc_now() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


class AppSetting(Base):
    """Key-value setting storage for runtime preferences."""

    __tablename__ = "app_settings"

    key: Mapped[str] = Column(String(100), primary_key=True)
    value: Mapped[str] = Column(Text, nullable=False)
    updated_at: Mapped[datetime] = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
