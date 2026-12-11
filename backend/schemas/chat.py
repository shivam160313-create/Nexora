"""Schemas for chat conversations, messages, and streaming responses."""

from datetime import datetime
import json
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MessageCreate(BaseModel):
    """Payload for creating a new message in a conversation."""

    content: str = Field(..., min_length=1, description="Text content of the message")
    language: str = Field(default="en", description="ISO language code, e.g. en, es, hi")


class MessageResponse(BaseModel):
    """Serialized message representation."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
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


class ConversationCreate(BaseModel):
    """Payload for initiating a conversation."""

    title: str = Field(default="New Conversation", max_length=255)
    language: str = Field(default="en", max_length=10)


class ConversationResponse(BaseModel):
    """Summary of a conversation item for list views."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    language: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ConversationDetailResponse(BaseModel):
    """Detailed conversation item including messages."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    language: str
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    messages: List[MessageResponse] = Field(default_factory=list)


class ConversationUpdate(BaseModel):
    """Payload for updating conversation metadata."""

    title: Optional[str] = Field(default=None, max_length=255)
    language: Optional[str] = Field(default=None, max_length=10)
    is_archived: Optional[bool] = None


class StreamChunk(BaseModel):
    """Streaming chunk payload for server-sent events."""

    type: str = Field(
        ...,
        description="Chunk type: 'text' | 'tool_start' | 'tool_result' | 'plan' | 'done' | 'error'",
    )
    content: str
    metadata: Optional[Dict[str, Any]] = None
