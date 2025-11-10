"""
Database Base Utilities

Provides SQLAlchemy async engine and session management.
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from typing import AsyncGenerator
import logging

logger = logging.getLogger(__name__)

# Base class for all models
Base = declarative_base()


def get_engine(database_url: str, echo: bool = False, pool_size: int = 20, max_overflow: int = 10):
    """
    Create async SQLAlchemy engine
    
    Args:
        database_url: Database connection URL (postgresql+asyncpg://...)
        echo: Echo SQL queries (for debugging)
        pool_size: Connection pool size
        max_overflow: Max connections beyond pool_size
    
    Returns:
        AsyncEngine instance
    
    Usage:
        engine = get_engine("postgresql+asyncpg://user:pass@host:port/db")
    """
    engine = create_async_engine(
        database_url,
        echo=echo,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_pre_ping=True,  # Verify connections before using
        pool_recycle=3600,   # Recycle connections after 1 hour
    )
    logger.info(f"Database engine created for {database_url.split('@')[-1]}")
    return engine


def get_session_factory(engine):
    """
    Create async session factory
    
    Args:
        engine: AsyncEngine instance
    
    Returns:
        async_sessionmaker instance
    
    Usage:
        SessionLocal = get_session_factory(engine)
        async with SessionLocal() as session:
            # Use session
    """
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )


async def get_db_session(session_factory) -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency function for FastAPI to get database session
    
    Args:
        session_factory: async_sessionmaker instance
    
    Yields:
        AsyncSession
    
    Usage in FastAPI:
        @app.get("/items")
        async def get_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with session_factory() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            await session.close()


async def init_database(engine, base=Base):
    """
    Initialize database (create tables)
    
    Args:
        engine: AsyncEngine instance
        base: Declarative base (default: Base)
    
    Usage:
        await init_database(engine)
    """
    async with engine.begin() as conn:
        await conn.run_sync(base.metadata.create_all)
    logger.info("Database tables created")


async def drop_database(engine, base=Base):
    """
    Drop all database tables
    
    WARNING: Use with caution!
    
    Args:
        engine: AsyncEngine instance
        base: Declarative base
    """
    async with engine.begin() as conn:
        await conn.run_sync(base.metadata.drop_all)
    logger.warning("Database tables dropped")
