from fastapi import FastAPI
from contextlib import asynccontextmanager
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from core.config import settings
from database import init_db
from api.routes import payments, health
from common.logging import setup_logging

logger = setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title="Payment Service", lifespan=lifespan)
app.include_router(health.router, tags=["Health"])
app.include_router(payments.router, prefix="/api/payments", tags=["Payments"])

