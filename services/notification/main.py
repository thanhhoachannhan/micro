from fastapi import FastAPI
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from core.config import settings
from api.routes import notifications, health
from common.logging import setup_logging

logger = setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)

app = FastAPI(title="Notification Service")
app.include_router(health.router, tags=["Health"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["Notifications"])

