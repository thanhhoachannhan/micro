"""API Gateway"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from core.config import settings
from core.proxy import proxy_request
from common.logging import setup_logging
from common.metrics.metrics import create_metrics_endpoint

logger = setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)

app = FastAPI(title="API Gateway", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes mapping
ROUTES = {
    "/api/auth": settings.AUTH_SERVICE_URL,
    "/api/users": settings.USER_SERVICE_URL,
    "/api/products": settings.PRODUCT_SERVICE_URL,
    "/api/orders": settings.ORDER_SERVICE_URL,
    "/api/cart": settings.CART_SERVICE_URL,
    "/api/payments": settings.PAYMENT_SERVICE_URL,
    "/api/inventory": settings.INVENTORY_SERVICE_URL,
    "/api/notifications": settings.NOTIFICATION_SERVICE_URL,
    "/api/reviews": settings.REVIEW_SERVICE_URL,
}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "api-gateway"}

# Add Prometheus metrics endpoint
app.get("/metrics")(create_metrics_endpoint())

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def gateway(request: Request, path: str):
    """Route requests to microservices"""
    full_path = f"/{path}"
    
    # Find matching service
    for route_prefix, service_url in ROUTES.items():
        if full_path.startswith(route_prefix):
            # Forward FULL PATH (don't strip prefix)
            # Services already have /api/* routes
            return await proxy_request(request, service_url, full_path)
    
    return {"error": "Service not found"}, 404

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.PORT, reload=True)

