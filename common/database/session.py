"""
Database Session Management

Async SQLAlchemy session management utilities.
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from typing import AsyncGenerator
import logging

logger = logging.getLogger(__name__)


def get_async_engine(
    database_url: str,
    echo: bool = False,
    pool_size: int = 20,
    max_overflow: int = 10
):
    """
    Create async SQLAlchemy engine
    
    Args:
        database_url: Database URL (e.g., postgresql+asyncpg://...)
        echo: Echo SQL queries
        pool_size: Connection pool size
        max_overflow: Max overflow connections
    
    Returns:
        AsyncEngine instance
    """
    engine = create_async_engine(
        database_url,
        echo=echo,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_pre_ping=True,  # Verify connections before using
        pool_recycle=3600,   # Recycle connections after 1 hour
    )
    
    logger.info(f"Database engine created: {database_url.split('@')[1] if '@' in database_url else database_url}")
    return engine


def get_session_maker(engine) -> async_sessionmaker:
    """
    Create async session maker
    
    Args:
        engine: AsyncEngine instance
    
    Returns:
        async_sessionmaker instance
    """
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )


async def get_db_session(session_maker: async_sessionmaker) -> AsyncGenerator[AsyncSession, None]:
    """
    Get database session (FastAPI dependency)
    
    Usage:
        async def get_db():
            async for session in get_db_session(AsyncSessionLocal):
                yield session
        
        @app.get("/items")
        async def get_items(db: AsyncSession = Depends(get_db)):
            ...
    
    Args:
        session_maker: async_sessionmaker instance
    
    Yields:
        AsyncSession
    """
    async with session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

