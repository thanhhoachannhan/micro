"""Product Service"""

from fastapi import FastAPI
from contextlib import asynccontextmanager
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from core.config import settings
from database import init_db
from api.routes import products, health
from common.logging import setup_logging
from common.metrics.metrics import create_metrics_endpoint

logger = setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting product-service...")
    await init_db()
    yield
    logger.info("Shutdown complete")

app = FastAPI(title="Product Service", lifespan=lifespan)
app.include_router(health.router, tags=["Health"])
app.include_router(products.router, prefix="/api/products", tags=["Products"])

# Add Prometheus metrics
app.get("/metrics", tags=["Monitoring"])(create_metrics_endpoint())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.PORT, reload=True)

