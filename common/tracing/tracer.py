"""
OpenTelemetry Distributed Tracing

Setup distributed tracing with Jaeger.
"""

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
import logging

logger = logging.getLogger(__name__)


def setup_tracing(
    service_name: str,
    jaeger_host: str = "localhost",
    jaeger_port: int = 6831
):
    """
    Setup distributed tracing with Jaeger
    
    Args:
        service_name: Name of the service
        jaeger_host: Jaeger agent host
        jaeger_port: Jaeger agent port
    
    Returns:
        Tracer instance
    
    Usage:
        tracer = setup_tracing("order-service")
    """
    try:
        # Create resource
        resource = Resource.create({"service.name": service_name})
        
        # Create tracer provider
        tracer_provider = TracerProvider(resource=resource)
        
        # Create Jaeger exporter
        jaeger_exporter = JaegerExporter(
            agent_host_name=jaeger_host,
            agent_port=jaeger_port,
        )
        
        # Create span processor
        span_processor = BatchSpanProcessor(jaeger_exporter)
        tracer_provider.add_span_processor(span_processor)
        
        # Set global tracer provider
        trace.set_tracer_provider(tracer_provider)
        
        logger.info(f"Tracing initialized for {service_name}")
        
        return trace.get_tracer(__name__)
    except Exception as e:
        logger.warning(f"Failed to setup tracing: {e}")
        # Return noop tracer if Jaeger not available
        return trace.get_tracer(__name__)


def instrument_app(app, service_name: str, jaeger_host: str = "localhost"):
    """
    Instrument FastAPI app with OpenTelemetry
    
    Args:
        app: FastAPI application instance
        service_name: Name of the service
        jaeger_host: Jaeger host
    
    Usage:
        from fastapi import FastAPI
        from common.tracing import instrument_app
        
        app = FastAPI()
        instrument_app(app, "auth-service")
    """
    try:
        # Setup tracing
        setup_tracing(service_name, jaeger_host)
        
        # Instrument FastAPI
        FastAPIInstrumentor.instrument_app(app)
        
        logger.info(f"FastAPI app instrumented for tracing")
    except Exception as e:
        logger.warning(f"Failed to instrument app: {e}")


def get_tracer(name: str = __name__):
    """
    Get tracer instance
    
    Usage:
        from common.tracing import get_tracer
        
        tracer = get_tracer(__name__)
        
        with tracer.start_as_current_span("operation"):
            # Do work
            pass
    """
    return trace.get_tracer(name)
