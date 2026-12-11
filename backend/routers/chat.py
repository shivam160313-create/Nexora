"""FastAPI Chat Router for NEXORA.

Provides RESTful endpoints (with Server-Sent Events SSE streaming),
SQLite persistence for conversations/messages, and real-time WebSocket communication.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from typing import Any, AsyncIterator, Optional
import uuid

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete as sql_delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from ..database import get_db, get_session_maker
from ..models.conversation import Conversation, Message
from ..services.ai.base import AIMessage
from ..services.ai.factory import get_ai_provider
from ..services.audit_service import record_audit_log
from ..services.tools import aws_tools, cost_tools, terraform_tools  # noqa: F401
from ..services.tools.registry import tool_registry
from ..services.workflow.engine import StreamChunk, WorkflowEngine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="", tags=["Chat & Conversations"])


# ---------------------------------------------------------------------------
# Request & Response Schemas
# ---------------------------------------------------------------------------

class CreateConversationRequest(BaseModel):
    title: Optional[str] = None
    language: str = "en"
    metadata: dict[str, Any] = Field(default_factory=dict)


class UpdateConversationRequest(BaseModel):
    title: Optional[str] = None
    language: Optional[str] = None
    is_archived: Optional[bool] = None
    isArchived: Optional[bool] = None


class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1)
    language: Optional[str] = None


class ToolApproveRequest(BaseModel):
    approval_token: str
    approved: bool = True


class MessageItem(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: str


class ConversationItem(BaseModel):
    id: str
    title: str
    language: str
    is_archived: bool
    message_count: int = 0
    created_at: str
    updated_at: str
    messages: list[MessageItem] = Field(default_factory=list)


class PaginatedConversations(BaseModel):
    conversations: list[ConversationItem]
    total: int
    page: int
    limit: int


# ---------------------------------------------------------------------------
# Serialization Helpers
# ---------------------------------------------------------------------------

def _iso(dt: datetime | str | None) -> str:
    if isinstance(dt, datetime):
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat()
    if isinstance(dt, str):
        return dt
    return datetime.now(timezone.utc).isoformat()


def _parse_metadata(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def _serialize_message(msg: Message) -> dict[str, Any]:
    return {
        "id": msg.id,
        "conversation_id": msg.conversation_id,
        "role": msg.role,
        "content": msg.content,
        "metadata": _parse_metadata(msg.metadata_json),
        "created_at": _iso(msg.created_at),
    }


def _serialize_conversation(
    conv: Conversation,
    messages: Optional[list[Message]] = None,
    message_count: Optional[int] = None,
) -> dict[str, Any]:
    msg_list = messages if messages is not None else list(conv.messages or [])
    count = message_count if message_count is not None else len(msg_list)
    return {
        "id": conv.id,
        "title": conv.title,
        "language": conv.language,
        "is_archived": bool(conv.is_archived),
        "message_count": count,
        "created_at": _iso(conv.created_at),
        "updated_at": _iso(conv.updated_at),
        "messages": [_serialize_message(m) for m in msg_list],
    }


# ---------------------------------------------------------------------------
# Global Workflow Engine Reference
# ---------------------------------------------------------------------------

_workflow_engine: Optional[WorkflowEngine] = None


async def get_engine() -> WorkflowEngine:
    """Dependency resolver for WorkflowEngine."""
    global _workflow_engine
    if _workflow_engine is None:
        provider = await get_ai_provider()
        _workflow_engine = WorkflowEngine(ai_provider=provider, tool_registry=tool_registry)
    return _workflow_engine


# ---------------------------------------------------------------------------
# REST Endpoints: Conversations CRUD (SQLite-backed)
# ---------------------------------------------------------------------------

@router.post("/conversations", response_model=ConversationItem, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    req: CreateConversationRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a new chat conversation session persisted in SQLite."""
    now = datetime.now(timezone.utc)
    conv = Conversation(
        id=str(uuid.uuid4()),
        title=(req.title or "New Cloud Conversation").strip() or "New Cloud Conversation",
        language=(req.language or "en").strip(),
        is_archived=False,
        created_at=now,
        updated_at=now,
    )
    db.add(conv)
    await db.flush()
    return _serialize_conversation(conv, messages=[], message_count=0)


@router.get("/conversations", response_model=PaginatedConversations)
async def list_conversations(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    is_archived: Optional[bool] = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    """List conversations with pagination, title search, and archive filtering."""
    base_stmt = select(Conversation)
    if is_archived is not None:
        base_stmt = base_stmt.where(Conversation.is_archived == is_archived)
    if search:
        base_stmt = base_stmt.where(Conversation.title.ilike(f"%{search}%"))

    count_stmt = select(func.count()).select_from(base_stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    offset = (page - 1) * limit
    paged_stmt = (
        base_stmt.options(selectinload(Conversation.messages))
        .order_by(Conversation.updated_at.desc())
        .offset(offset)
        .limit(limit)
    )
    convs = (await db.execute(paged_stmt)).scalars().all()
    items = [_serialize_conversation(c) for c in convs]
    return {"conversations": items, "total": total, "page": page, "limit": limit}


@router.get("/conversations/{conversation_id}", response_model=ConversationItem)
async def get_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get single conversation details including full message history."""
    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conversation_id)
    )
    conv = (await db.execute(stmt)).scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return _serialize_conversation(conv)


@router.patch("/conversations/{conversation_id}", response_model=ConversationItem)
async def update_conversation(
    conversation_id: str,
    req: UpdateConversationRequest,
    db: AsyncSession = Depends(get_db),
):
    """Update conversation title, language, or archive status."""
    stmt = (
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.id == conversation_id)
    )
    conv = (await db.execute(stmt)).scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    if req.title is not None and req.title.strip():
        conv.title = req.title.strip()[:255]
    if req.language is not None:
        conv.language = req.language.strip()[:10]
    archived = req.is_archived if req.is_archived is not None else req.isArchived
    if archived is not None:
        conv.is_archived = archived
    conv.updated_at = datetime.now(timezone.utc)
    await db.flush()
    return _serialize_conversation(conv)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a conversation and all its associated messages."""
    stmt = select(Conversation).where(Conversation.id == conversation_id)
    conv = (await db.execute(stmt)).scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.delete(conv)
    await db.flush()
    return None


@router.delete("/conversations", status_code=status.HTTP_200_OK)
async def clear_all_conversations(
    db: AsyncSession = Depends(get_db),
):
    """Delete all conversations and messages (used from Settings danger zone)."""
    await db.execute(sql_delete(Message))
    await db.execute(sql_delete(Conversation))
    await record_audit_log(
        db,
        action_type="chat",
        input_summary="Cleared all conversation history",
        result_status="success",
        risk_level="medium",
    )
    return {"status": "cleared"}


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageItem])
async def get_conversation_messages(
    conversation_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve all messages for a specific conversation."""
    conv = (
        await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    ).scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    msgs = (
        await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
    ).scalars().all()
    return [_serialize_message(m) for m in msgs]


# ---------------------------------------------------------------------------
# REST Endpoint: Send Message with Server-Sent Events (SSE)
# ---------------------------------------------------------------------------

def _auto_title_if_default(conv: Conversation, user_content: str) -> None:
    """Update default conversation title from the first user prompt."""
    if conv.title in ("New Cloud Conversation", "New Conversation"):
        words = user_content.strip().split()
        if words:
            conv.title = " ".join(words[:6])[:255]


@router.post("/conversations/{conversation_id}/messages")
async def send_message_sse(
    conversation_id: str,
    req: SendMessageRequest,
    engine: WorkflowEngine = Depends(get_engine),
    session_maker: async_sessionmaker[AsyncSession] = Depends(get_session_maker),
):
    """Send a user message and receive an SSE stream of AI and tool responses."""
    user_text = req.content.strip()
    if not user_text:
        raise HTTPException(status_code=422, detail="Message content cannot be empty")

    # Persist user message and load history before opening stream
    async with session_maker() as db:
        conv = (
            await db.execute(select(Conversation).where(Conversation.id == conversation_id))
        ).scalar_one_or_none()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found")

        target_lang = req.language or conv.language or "en"
        now = datetime.now(timezone.utc)

        prior_msgs = (
            await db.execute(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at.asc())
            )
        ).scalars().all()
        ai_history = [AIMessage(role=m.role, content=m.content) for m in prior_msgs if m.role in ("user", "assistant")]

        user_msg = Message(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            role="user",
            content=user_text,
            metadata_json=json.dumps({"language": target_lang}),
            created_at=now,
        )
        db.add(user_msg)
        _auto_title_if_default(conv, user_text)
        conv.updated_at = now
        await db.commit()

    is_mock_ai = bool(getattr(engine.ai_provider, "is_mock", False))
    provider_name = str(getattr(engine.ai_provider, "provider_name", "mock"))

    async def event_generator() -> AsyncIterator[str]:
        assistant_content_parts: list[str] = []
        pending_plan_meta: Optional[dict[str, Any]] = None
        tool_events: list[dict[str, Any]] = []

        try:
            async for chunk in engine.process_message(
                conversation_id=conversation_id,
                user_message=user_text,
                conversation_history=ai_history,
                language=target_lang,
            ):
                if chunk.type == "text" and chunk.content:
                    assistant_content_parts.append(chunk.content)
                elif chunk.type == "plan":
                    pending_plan_meta = {
                        "toolName": chunk.metadata.get("tool_name"),
                        "riskLevel": str(chunk.metadata.get("risk_level", "high")).lower(),
                        "approvalToken": chunk.metadata.get("approval_token"),
                        "toolStatus": "pending_approval",
                        "plan": {
                            "title": chunk.metadata.get("tool_name", "Cloud Action"),
                            "description": chunk.content,
                            "resources": [
                                {"type": "aws_resource", "name": r, "action": "create"}
                                for r in (chunk.metadata.get("affected_resources") or ["Target AWS Resource"])
                            ],
                            "estimatedCost": chunk.metadata.get("estimated_cost", "Simulated / Est."),
                            "riskLevel": str(chunk.metadata.get("risk_level", "high")).lower(),
                            "requiresApproval": True,
                        },
                    }
                elif chunk.type == "tool_result":
                    tool_events.append({
                        "toolName": chunk.metadata.get("tool_name"),
                        "success": chunk.metadata.get("success", True),
                    })

                yield f"data: {json.dumps(chunk.to_dict())}\n\n"

            full_assistant_text = "".join(assistant_content_parts).strip()
            if not full_assistant_text and pending_plan_meta:
                full_assistant_text = pending_plan_meta["plan"]["description"]

            if full_assistant_text or pending_plan_meta:
                msg_meta: dict[str, Any] = {
                    "language": target_lang,
                    "isMock": is_mock_ai,
                    "isMockAi": is_mock_ai,
                    "provider": provider_name,
                }
                if tool_events:
                    msg_meta["toolsExecuted"] = tool_events
                if pending_plan_meta:
                    msg_meta.update(pending_plan_meta)

                async with session_maker() as db:
                    now_done = datetime.now(timezone.utc)
                    assistant_msg = Message(
                        id=str(uuid.uuid4()),
                        conversation_id=conversation_id,
                        role="assistant",
                        content=full_assistant_text,
                        metadata_json=json.dumps(msg_meta),
                        created_at=now_done,
                    )
                    db.add(assistant_msg)
                    conv_row = (
                        await db.execute(select(Conversation).where(Conversation.id == conversation_id))
                    ).scalar_one_or_none()
                    if conv_row:
                        conv_row.updated_at = now_done

                    await record_audit_log(
                        db,
                        action_type="chat",
                        tool_name=tool_events[-1]["toolName"] if tool_events else None,
                        risk_level="medium" if pending_plan_meta else "low",
                        input_summary=user_text[:240],
                        result_status="pending_approval" if pending_plan_meta else "success",
                        result_summary=f"Provider={provider_name} (mock={is_mock_ai})",
                    )
                    await db.commit()

        except Exception as exc:
            logger.error("SSE stream error: %s", exc, exc_info=True)
            err_chunk = StreamChunk(type="error", content=str(exc))
            yield f"data: {json.dumps(err_chunk.to_dict())}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ---------------------------------------------------------------------------
# REST Endpoint: Approve Tool Action
# ---------------------------------------------------------------------------

@router.post("/tools/approve")
async def approve_tool_action(
    req: ToolApproveRequest,
    engine: WorkflowEngine = Depends(get_engine),
    db: AsyncSession = Depends(get_db),
):
    """Approve or reject a pending HIGH-risk or CRITICAL-risk tool operation."""
    result = await engine.execute_approved_action(
        approval_token=req.approval_token,
        approved=req.approved,
    )
    res_data = getattr(result, "result", getattr(result, "data", None))

    await record_audit_log(
        db,
        action_type="tool_call",
        tool_name=result.tool_name,
        risk_level="high",
        input_summary=f"Approval token {req.approval_token[:8]}... approved={req.approved}",
        result_status="success" if result.success else ("rejected" if not req.approved else "failed"),
        result_summary=str(result.error or "Executed in simulated/mock mode")[:500],
        user_approved=req.approved,
    )

    return {
        "success": result.success,
        "tool_name": result.tool_name,
        "data": res_data,
        "result": res_data,
        "error": result.error,
        "requires_approval": result.requires_approval,
        "is_simulated": True,
    }


# ---------------------------------------------------------------------------
# WebSocket Endpoint: Real-Time Chat
# ---------------------------------------------------------------------------

@router.websocket("/ws/chat/{conversation_id}")
async def websocket_chat_endpoint(
    websocket: WebSocket,
    conversation_id: str,
    session_maker: async_sessionmaker[AsyncSession] = Depends(get_session_maker),
):
    """Bidirectional WebSocket connection for interactive streaming chat and approvals."""
    await websocket.accept()

    async with session_maker() as db:
        conv = (
            await db.execute(select(Conversation).where(Conversation.id == conversation_id))
        ).scalar_one_or_none()
        if not conv:
            now = datetime.now(timezone.utc)
            conv = Conversation(
                id=str(uuid.uuid4()),
                title="WebSocket Session",
                language="en",
                is_archived=False,
                created_at=now,
                updated_at=now,
            )
            db.add(conv)
            await db.commit()
            conversation_id = conv.id
        default_lang = conv.language

    engine = await get_engine()
    is_mock_ai = bool(getattr(engine.ai_provider, "is_mock", False))
    provider_name = str(getattr(engine.ai_provider, "provider_name", "mock"))
    logger.info("WebSocket chat connected for conversation %s", conversation_id)

    try:
        while True:
            raw_text = await websocket.receive_text()
            try:
                data = json.loads(raw_text)
            except Exception:
                await websocket.send_json({
                    "type": "error",
                    "content": "Invalid JSON format received",
                    "metadata": {},
                })
                continue

            msg_type = data.get("type", "message")

            if msg_type == "message":
                user_text = str(data.get("content", "")).strip()
                if not user_text:
                    continue
                language = data.get("language") or default_lang or "en"

                async with session_maker() as db:
                    prior_msgs = (
                        await db.execute(
                            select(Message)
                            .where(Message.conversation_id == conversation_id)
                            .order_by(Message.created_at.asc())
                        )
                    ).scalars().all()
                    ai_history = [AIMessage(role=m.role, content=m.content) for m in prior_msgs if m.role in ("user", "assistant")]

                    now = datetime.now(timezone.utc)
                    db.add(
                        Message(
                            id=str(uuid.uuid4()),
                            conversation_id=conversation_id,
                            role="user",
                            content=user_text,
                            metadata_json=json.dumps({"language": language}),
                            created_at=now,
                        )
                    )
                    conv_row = (
                        await db.execute(select(Conversation).where(Conversation.id == conversation_id))
                    ).scalar_one_or_none()
                    if conv_row:
                        _auto_title_if_default(conv_row, user_text)
                        conv_row.updated_at = now
                    await db.commit()

                assistant_parts: list[str] = []
                async for chunk in engine.process_message(
                    conversation_id=conversation_id,
                    user_message=user_text,
                    conversation_history=ai_history,
                    language=language,
                ):
                    if chunk.type == "text" and chunk.content:
                        assistant_parts.append(chunk.content)
                    await websocket.send_json(chunk.to_dict())

                full_reply = "".join(assistant_parts).strip()
                if full_reply:
                    async with session_maker() as db:
                        now_reply = datetime.now(timezone.utc)
                        db.add(
                            Message(
                                id=str(uuid.uuid4()),
                                conversation_id=conversation_id,
                                role="assistant",
                                content=full_reply,
                                metadata_json=json.dumps({
                                    "language": language,
                                    "isMock": is_mock_ai,
                                    "isMockAi": is_mock_ai,
                                    "provider": provider_name,
                                }),
                                created_at=now_reply,
                            )
                        )
                        await db.commit()

            elif msg_type == "approve":
                approval_token = data.get("approval_token", "")
                approved = bool(data.get("approved", True))

                result = await engine.execute_approved_action(
                    approval_token=approval_token,
                    approved=approved,
                )
                res_data = getattr(result, "result", getattr(result, "data", None))
                await websocket.send_json({
                    "type": "tool_result",
                    "content": "Action executed (simulated)." if result.success else f"Action failed: {result.error}",
                    "metadata": {
                        "tool_name": result.tool_name,
                        "success": result.success,
                        "data": res_data,
                        "result": res_data,
                        "error": result.error,
                    },
                })

            else:
                await websocket.send_json({
                    "type": "error",
                    "content": f"Unsupported message type: '{msg_type}'",
                    "metadata": {},
                })

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected for conversation %s", conversation_id)
    except Exception as exc:
        logger.error("WebSocket exception: %s", exc, exc_info=True)
        try:
            await websocket.send_json({
                "type": "error",
                "content": str(exc),
                "metadata": {"error_type": type(exc).__name__},
            })
        except Exception:
            pass
