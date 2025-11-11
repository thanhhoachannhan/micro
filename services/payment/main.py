from fastapi import FastAPI
from contextlib import asynccontextmanager
import sys, os
import asyncio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from core.config import settings
from database import init_db
from api.routes import payments, health
from common.logging import setup_logging
from common.metrics.metrics import create_metrics_endpoint

logger = setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title="Payment Service", lifespan=lifespan)
app.include_router(health.router, tags=["Health"])
app.include_router(payments.router, prefix="/api/payments", tags=["Payments"])

# Add Prometheus metrics
app.get("/metrics", tags=["Monitoring"])(create_metrics_endpoint())

