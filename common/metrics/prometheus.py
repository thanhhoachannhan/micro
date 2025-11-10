"""
Prometheus Metrics

Common metrics for all services.
"""

from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response

# HTTP Metrics (exported from middleware)
from common.middleware.metrics_middleware import (
    http_requests_total,
    http_request_duration_seconds,
    http_requests_in_progress
)

# Business Metrics (to be used by services)
orders_created_total = Counter(
    'orders_created_total',
    'Total orders created',
    ['status']
)

orders_revenue_total = Counter(
    'orders_revenue_total',
    'Total revenue from orders',
    ['currency']
)

active_users = Gauge(
    'active_users',
    'Number of currently active users'
)

# Database Metrics
db_queries_total = Counter(
    'db_queries_total',
    'Total database queries',
    ['operation', 'table']
)

db_query_duration_seconds = Histogram(
    'db_query_duration_seconds',
    'Database query duration',
    ['operation', 'table']
)

# Cache Metrics
cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits'
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses'
)


def expose_metrics() -> Response:
    """
    Endpoint to expose metrics for Prometheus
    
    Usage in FastAPI:
        from common.metrics import expose_metrics
        
        @app.get("/metrics")
        async def metrics():
            return expose_metrics()
    """
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )
