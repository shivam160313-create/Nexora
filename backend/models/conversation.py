"""Conversation and Message models for NEXORA chat interface."""

from datetime import datetime, timezone
from typing import List
import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, relationship

from ..database import Base


def generate_uuid() -> str:
    """Generate a UUID4 string."""
    return str(uuid.uuid4())


def utc_now() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


class Conversation(Base):
    """Conversation entity tracking a user chat session."""

    __tablename__ = "conversations"

    id: Mapped[str] = Column(String(36), primary_key=True, default=generate_uuid)
    title: Mapped[str] = Column(String(255), nullable=False, default="New Conversation")
    language: Mapped[str] = Column(String(10), nullable=False, default="en")
    created_at: Mapped[datetime] = Column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
    is_archived: Mapped[bool] = Column(Boolean, nullable=False, default=False)

    messages: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(Base):
    """Individual message within a conversation."""

    __tablename__ = "messages"

    id: Mapped[str] = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id: Mapped[str] = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = Column(
        String(20), nullable=False
    )  # "user" | "assistant" | "system" | "tool"
    content: Mapped[str] = Column(Text, nullable=False, default="")
    metadata_json: Mapped[str] = Column(
        Text, nullable=False, default="{}"
    )  # JSON blob for tool calls, plan previews, etc.
    created_at: Mapped[datetime] = Column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    conversation: Mapped["Conversation"] = relationship(
        "Conversation", back_populates="messages"
    )
