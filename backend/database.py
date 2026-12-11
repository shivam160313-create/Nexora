"""Async SQLAlchemy database setup and session management."""

from collections.abc import AsyncGenerator
import logging
from pathlib import Path
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from .config import get_settings

logger = logging.getLogger("nexora.database")
settings = get_settings()


def _resolve_database_url(url: str) -> str:
    """Resolve relative default SQLite path to project root nexora.db regardless of cwd."""
    if url == "sqlite+aiosqlite:///./nexora.db":
        db_path = Path(__file__).resolve().parent.parent / "nexora.db"
        return f"sqlite+aiosqlite:///{db_path.as_posix()}"
    return url


# Engine setup
engine = create_async_engine(
    _resolve_database_url(settings.DATABASE_URL),
    echo=settings.DEBUG,
    future=True,
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""
    pass


def get_session_maker() -> async_sessionmaker[AsyncSession]:
    """Return the active async session maker (overridable in tests)."""
    return AsyncSessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency yielding an async database session with automatic transaction management."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """Initialize database tables from all declared models."""
    # Ensure all models are registered with Base.metadata before creating tables
    from . import models  # noqa: F401

    logger.info("Initializing database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables initialized successfully.")


async def close_db() -> None:
    """Close database engine connections."""
    logger.info("Closing database engine connections...")
    await engine.dispose()
    logger.info("Database engine connections closed.")
