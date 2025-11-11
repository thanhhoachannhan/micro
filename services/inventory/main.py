from fastapi import FastAPI
from contextlib import asynccontextmanager
import sys, os
import asyncio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from core.config import settings
from database import init_db
from api.routes import inventory, health
from common.logging import setup_logging
from common.metrics.metrics import create_metrics_endpoint

logger = setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)

# Import async RabbitMQ consumer
from events.consumer_async import AsyncInventoryEventConsumer

consumer_instance = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global consumer_instance
    await init_db()
    
    # Start async RabbitMQ consumer in background
    consumer_instance = AsyncInventoryEventConsumer()
    consumer_task = asyncio.create_task(consumer_instance.start_consuming())
    logger.info("🐰 Started async RabbitMQ consumer for order events")
    
    yield
    
    # Cleanup
    if consumer_instance:
        await consumer_instance.close()

app = FastAPI(title="Inventory Service", lifespan=lifespan)
app.include_router(health.router, tags=["Health"])
app.include_router(inventory.router, prefix="/api/inventory", tags=["Inventory"])

# Add Prometheus metrics
app.get("/metrics", tags=["Monitoring"])(create_metrics_endpoint())

