"""Health check endpoints for NEXORA backend."""

from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..database import get_db

router = APIRouter(prefix="/health", tags=["Health"])
settings = get_settings()


@router.get("", response_model=Dict[str, Any])
async def get_health() -> Dict[str, Any]:
    """Basic health check verifying the API service is active."""
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "ai_provider": settings.AI_PROVIDER,
        "cloud_provider": settings.CLOUD_PROVIDER,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/detailed", response_model=Dict[str, Any])
async def get_detailed_health(
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Detailed health check validating database connectivity and core services."""
    db_status = "unknown"
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:
        db_status = f"unhealthy: {type(exc).__name__}"

    return {
        "status": "ok" if db_status == "connected" else "degraded",
        "version": settings.APP_VERSION,
        "app_name": settings.APP_NAME,
        "ai_provider": settings.AI_PROVIDER,
        "cloud_provider": settings.CLOUD_PROVIDER,
        "voice_provider": settings.VOICE_PROVIDER,
        "database": db_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
