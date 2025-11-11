"""Prometheus metrics module"""
from .metrics import create_metrics_endpoint

# Try to import from prometheus if it exists
try:
    from .prometheus import (
        http_requests_total,
        http_request_duration_seconds,
        http_requests_in_progress,
        expose_metrics,
    )
    __all__ = [
        "create_metrics_endpoint",
        "http_requests_total",
        "http_request_duration_seconds",
        "http_requests_in_progress",
        "expose_metrics",
    ]
except ImportError:
    __all__ = ["create_metrics_endpoint"]
