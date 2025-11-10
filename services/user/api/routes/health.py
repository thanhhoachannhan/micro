"""Health routes"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from database import get_db

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check"""
    return {"status": "healthy", "service": "user-service"}


@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """Readiness check"""
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "ready", "checks": {"database": True}}
    except Exception as e:
        return {"status": "not_ready", "checks": {"database": False, "error": str(e)}}

