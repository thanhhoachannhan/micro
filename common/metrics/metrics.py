"""
Simple Prometheus Metrics Endpoint
"""

from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response


def create_metrics_endpoint():
    """Create Prometheus metrics endpoint"""
    async def metrics():
        """Expose Prometheus metrics"""
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST
        )
    return metrics

