"""Settings router for retrieving non-secret configuration and updating preferences."""

from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import get_settings
from ..database import get_db
from ..models.setting import AppSetting
from ..schemas.settings import SettingsConfigResponse, SettingsUpdateRequest
from ..services.audit_service import record_audit_log

router = APIRouter(prefix="/settings", tags=["Settings"])
settings = get_settings()


async def get_setting_value(
    db: AsyncSession, key: str, default: str
) -> str:
    """Retrieve runtime setting by key or fallback to default."""
    stmt = select(AppSetting).where(AppSetting.key == key)
    result = await db.execute(stmt)
    entry = result.scalar_one_or_none()
    return entry.value if entry else default


async def set_setting_value(db: AsyncSession, key: str, value: str) -> None:
    """Upsert a runtime setting entry."""
    stmt = select(AppSetting).where(AppSetting.key == key)
    result = await db.execute(stmt)
    entry = result.scalar_one_or_none()
    if entry:
        entry.value = value
    else:
        entry = AppSetting(key=key, value=value)
        db.add(entry)


@router.get("/config", response_model=SettingsConfigResponse)
async def get_config(
    db: AsyncSession = Depends(get_db),
) -> SettingsConfigResponse:
    """Return non-sensitive application settings and active provider configurations."""
    current_lang = await get_setting_value(db, "language", "en")
    theme = await get_setting_value(db, "theme", "dark")

    return SettingsConfigResponse(
        app_name=settings.APP_NAME,
        app_version=settings.APP_VERSION,
        ai_provider=settings.AI_PROVIDER,
        cloud_provider=settings.CLOUD_PROVIDER,
        voice_provider=settings.VOICE_PROVIDER,
        debug=settings.DEBUG,
        cors_origins=settings.CORS_ORIGINS,
        rate_limit=settings.RATE_LIMIT,
        supported_languages=["en", "hi", "hinglish"],
        current_language=current_lang,
        theme=theme,
        aws_region=settings.AWS_DEFAULT_REGION,
        is_mock_mode=(settings.AI_PROVIDER == "mock" or settings.CLOUD_PROVIDER == "mock"),
    )


@router.put("/config", response_model=SettingsConfigResponse)
async def update_config(
    payload: SettingsUpdateRequest,
    db: AsyncSession = Depends(get_db),
) -> SettingsConfigResponse:
    """Update runtime settings like default language and theme preference."""
    if payload.language is not None:
        await set_setting_value(db, "language", payload.language)
    if payload.theme is not None:
        await set_setting_value(db, "theme", payload.theme)

    await db.flush()
    await record_audit_log(
        db,
        action_type="settings",
        tool_name="update_config",
        risk_level="low",
        input_summary=f"Updated settings: language={payload.language}, theme={payload.theme}",
        result_status="success",
    )

    current_lang = await get_setting_value(db, "language", "en")
    theme = await get_setting_value(db, "theme", "dark")

    return SettingsConfigResponse(
        app_name=settings.APP_NAME,
        app_version=settings.APP_VERSION,
        ai_provider=settings.AI_PROVIDER,
        cloud_provider=settings.CLOUD_PROVIDER,
        voice_provider=settings.VOICE_PROVIDER,
        debug=settings.DEBUG,
        cors_origins=settings.CORS_ORIGINS,
        rate_limit=settings.RATE_LIMIT,
        supported_languages=["en", "hi", "hinglish"],
        current_language=current_lang,
        theme=theme,
        aws_region=settings.AWS_DEFAULT_REGION,
        is_mock_mode=(settings.AI_PROVIDER == "mock" or settings.CLOUD_PROVIDER == "mock"),
    )
