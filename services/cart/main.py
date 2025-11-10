"""Cart Service"""

from fastapi import FastAPI
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from core.config import settings
from api.routes import cart, health
from common.logging import setup_logging

logger = setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)

app = FastAPI(title="Cart Service", version="1.0.0")
app.include_router(health.router, tags=["Health"])
app.include_router(cart.router, prefix="/api/cart", tags=["Cart"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.PORT, reload=True)

