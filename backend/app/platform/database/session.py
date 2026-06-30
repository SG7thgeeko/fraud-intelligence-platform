"""
platform/database/session.py
Async SQLAlchemy session factory.
Usage:
    async with get_db() as db:
        result = await db.execute(select(Transaction))
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.platform.config.loader import get_settings

settings = get_settings()

# Async engine — pool_pre_ping checks connections are alive before use
engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.debug,  # Log SQL queries in debug mode
)

# Session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


@asynccontextmanager
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager for database sessions.
    Commits on success, rolls back on exception.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_db_dependency() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency injection version of get_db.
    Usage: db: AsyncSession = Depends(get_db_dependency)
    """
    async with get_db() as session:
        yield session


async def create_all_tables() -> None:
    """Create all tables defined in ORM models. Called on startup."""
    from app.shared.models import import_all_models  # noqa: F401
    from app.platform.database.base import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def dispose_engine() -> None:
    """Dispose the engine pool. Called on shutdown."""
    await engine.dispose()
