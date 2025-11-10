"""
Structured JSON Logging

Provides structured logging with correlation IDs for distributed tracing.
"""

import logging
import json
import sys
from datetime import datetime
from typing import Any, Dict
import traceback
from contextvars import ContextVar

# Context variables for request tracking
trace_id_var: ContextVar[str] = ContextVar('trace_id', default='')
request_id_var: ContextVar[str] = ContextVar('request_id', default='')


class JSONFormatter(logging.Formatter):
    """
    Custom JSON formatter for structured logging
    
    Outputs logs in JSON format with:
    - timestamp
    - level
    - logger name
    - message
    - trace_id / request_id (if available)
    - exception info
    - custom fields
    """
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service_name": getattr(record, "service_name", "unknown"),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add trace and request IDs from context
        trace_id = trace_id_var.get()
        request_id = request_id_var.get()
        if trace_id:
            log_data["trace_id"] = trace_id
        if request_id:
            log_data["request_id"] = request_id
        
        # Add exception info
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": traceback.format_exception(*record.exc_info)
            }
        
        # Add custom fields from extra
        if hasattr(record, "extra_data"):
            log_data["extra"] = record.extra_data
        
        return json.dumps(log_data)


def setup_logging(service_name: str, level: str = "INFO") -> logging.Logger:
    """
    Setup logging configuration
    
    Args:
        service_name: Name of the service
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    
    Returns:
        Configured logger
    
    Usage:
        logger = setup_logging("auth-service", "INFO")
        logger.info("Service started")
        logger.error("Error occurred", extra={"extra_data": {"user_id": "123"}})
    """
    # Create logger
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, level.upper()))
    
    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Console handler with JSON formatter
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(JSONFormatter())
    logger.addHandler(console_handler)
    
    # Add service name to all log records
    old_factory = logging.getLogRecordFactory()
    
    def record_factory(*args, **kwargs):
        record = old_factory(*args, **kwargs)
        record.service_name = service_name
        return record
    
    logging.setLogRecordFactory(record_factory)
    
    # Log initial message
    logger.info(f"{service_name} logging initialized", extra={
        "extra_data": {
            "service": service_name,
            "log_level": level
        }
    })
    
    return logger


# Helper functions for setting context
def set_trace_id(trace_id: str):
    """Set trace ID in context"""
    trace_id_var.set(trace_id)


def set_request_id(request_id: str):
    """Set request ID in context"""
    request_id_var.set(request_id)


def get_trace_id() -> str:
    """Get trace ID from context"""
    return trace_id_var.get()


def get_request_id() -> str:
    """Get request ID from context"""
    return request_id_var.get()

