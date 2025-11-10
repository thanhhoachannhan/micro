# Logging, Monitoring & Tracing (Observability)

## 1. Tổng Quan Observability Stack

Observability có 3 pillars chính:

| Pillar | Technology | Purpose | Port |
|--------|-----------|---------|------|
| **Logging** | ELK Stack | Centralized logs, search, analysis | 9200, 5601 |
| **Metrics** | Prometheus + Grafana | System metrics, alerting | 9090, 3000 |
| **Tracing** | Jaeger | Distributed request tracing | 16686, 14268 |

```
┌──────────────────────────────────────────────────────────────┐
│                    Observability Stack                        │
│                                                              │
│  ┌────────────┐   ┌────────────┐   ┌────────────┐          │
│  │   Logs     │   │  Metrics   │   │   Traces   │          │
│  │   (ELK)    │   │(Prometheus)│   │  (Jaeger)  │          │
│  └──────┬─────┘   └──────┬─────┘   └──────┬─────┘          │
│         │                │                │                  │
│         └────────────────┴────────────────┘                  │
│                          │                                   │
│                    Microservices                             │
│         (instrumented with logging, metrics, tracing)        │
└──────────────────────────────────────────────────────────────┘
```

---

## 2. ELK Stack (Logging)

### 2.1. Docker Compose Setup

```yaml
# docker-compose.yml
services:
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.11.0
    container_name: elasticsearch
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    ports:
      - "9200:9200"
      - "9300:9300"
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data
    networks:
      - microservices-network
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:9200/_cluster/health || exit 1"]
      interval: 30s
      timeout: 10s
      retries: 5

  logstash:
    image: docker.elastic.co/logstash/logstash:8.11.0
    container_name: logstash
    ports:
      - "5044:5044"
      - "5000:5000/tcp"
      - "5000:5000/udp"
      - "9600:9600"
    volumes:
      - ./config/logstash/logstash.conf:/usr/share/logstash/pipeline/logstash.conf:ro
    environment:
      - "LS_JAVA_OPTS=-Xms256m -Xmx256m"
    depends_on:
      - elasticsearch
    networks:
      - microservices-network

  kibana:
    image: docker.elastic.co/kibana/kibana:8.11.0
    container_name: kibana
    ports:
      - "5601:5601"
    environment:
      ELASTICSEARCH_HOSTS: http://elasticsearch:9200
    depends_on:
      - elasticsearch
    networks:
      - microservices-network

volumes:
  elasticsearch_data:
```

### 2.2. Logstash Configuration

```conf
# config/logstash/logstash.conf
input {
  tcp {
    port => 5000
    codec => json
  }
  udp {
    port => 5000
    codec => json
  }
}

filter {
  # Parse JSON logs
  if [message] =~ /^\{.*\}$/ {
    json {
      source => "message"
    }
  }
  
  # Add timestamp
  date {
    match => ["timestamp", "ISO8601"]
    target => "@timestamp"
  }
  
  # Extract service name
  if [service_name] {
    mutate {
      add_field => { "service" => "%{service_name}" }
    }
  }
  
  # Extract trace ID for correlation
  if [trace_id] {
    mutate {
      add_field => { "trace" => "%{trace_id}" }
    }
  }
}

output {
  elasticsearch {
    hosts => ["elasticsearch:9200"]
    index => "microservices-logs-%{+YYYY.MM.dd}"
  }
  
  # Debug output
  stdout {
    codec => rubydebug
  }
}
```

### 2.3. Structured Logging in FastAPI

```python
# common/logging/logger.py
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
    """
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service_name": record.__dict__.get("service_name", "unknown"),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add trace and request IDs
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
        
        # Add custom fields
        if hasattr(record, "extra_data"):
            log_data.update(record.extra_data)
        
        return json.dumps(log_data)

def setup_logging(service_name: str, level: str = "INFO"):
    """
    Setup logging configuration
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
    
    return logger

# Usage
logger = setup_logging("order-service", "INFO")
```

### 2.4. Logging Middleware

```python
# common/middleware/logging_middleware.py
from fastapi import Request, Response
import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
import logging

logger = logging.getLogger(__name__)

class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Log all HTTP requests with timing
    """
    
    async def dispatch(self, request: Request, call_next):
        # Generate request ID
        request_id = str(uuid.uuid4())
        request_id_var.set(request_id)
        
        # Get or generate trace ID
        trace_id = request.headers.get("X-Trace-ID", str(uuid.uuid4()))
        trace_id_var.set(trace_id)
        
        # Log request
        start_time = time.time()
        
        logger.info(
            "Request started",
            extra={
                "extra_data": {
                    "request_id": request_id,
                    "trace_id": trace_id,
                    "method": request.method,
                    "path": request.url.path,
                    "client_ip": request.client.host,
                    "user_agent": request.headers.get("user-agent")
                }
            }
        )
        
        # Process request
        try:
            response = await call_next(request)
            
            # Log response
            duration = time.time() - start_time
            
            logger.info(
                "Request completed",
                extra={
                    "extra_data": {
                        "request_id": request_id,
                        "trace_id": trace_id,
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": response.status_code,
                        "duration_ms": round(duration * 1000, 2)
                    }
                }
            )
            
            # Add headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Trace-ID"] = trace_id
            
            return response
        
        except Exception as e:
            # Log error
            duration = time.time() - start_time
            
            logger.error(
                f"Request failed: {str(e)}",
                exc_info=True,
                extra={
                    "extra_data": {
                        "request_id": request_id,
                        "trace_id": trace_id,
                        "method": request.method,
                        "path": request.url.path,
                        "duration_ms": round(duration * 1000, 2)
                    }
                }
            )
            
            raise

# Apply middleware
app.add_middleware(LoggingMiddleware)
```

### 2.5. Application Logging

```python
# In service code
import logging

logger = logging.getLogger(__name__)

@router.post("/orders")
async def create_order(data: OrderCreate, user_id: str):
    logger.info(
        "Creating order",
        extra={
            "extra_data": {
                "user_id": user_id,
                "items_count": len(data.items),
                "total": data.total
            }
        }
    )
    
    try:
        order = await order_service.create_order(data, user_id)
        
        logger.info(
            "Order created successfully",
            extra={
                "extra_data": {
                    "order_id": str(order.id),
                    "user_id": user_id
                }
            }
        )
        
        return order
    
    except Exception as e:
        logger.error(
            "Failed to create order",
            exc_info=True,
            extra={
                "extra_data": {
                    "user_id": user_id,
                    "error_type": type(e).__name__
                }
            }
        )
        raise
```

---

## 3. Prometheus & Grafana (Metrics)

### 3.1. Docker Compose Setup

```yaml
services:
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./config/prometheus/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.enable-lifecycle'
    networks:
      - microservices-network

  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin123
      - GF_USERS_ALLOW_SIGN_UP=false
    volumes:
      - grafana_data:/var/lib/grafana
      - ./config/grafana/provisioning:/etc/grafana/provisioning:ro
    depends_on:
      - prometheus
    networks:
      - microservices-network

volumes:
  prometheus_data:
  grafana_data:
```

### 3.2. Prometheus Configuration

```yaml
# config/prometheus/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: 'microservices'
    environment: 'development'

scrape_configs:
  # API Gateway
  - job_name: 'api-gateway'
    static_configs:
      - targets: ['api-gateway:8000']
    metrics_path: '/metrics'
  
  # Auth Service
  - job_name: 'auth-service'
    static_configs:
      - targets: ['auth-service:8001']
    metrics_path: '/metrics'
  
  # User Service
  - job_name: 'user-service'
    static_configs:
      - targets: ['user-service:8002']
    metrics_path: '/metrics'
  
  # Product Service
  - job_name: 'product-service'
    static_configs:
      - targets: ['product-service:8003']
    metrics_path: '/metrics'
  
  # Order Service
  - job_name: 'order-service'
    static_configs:
      - targets: ['order-service:8004']
    metrics_path: '/metrics'
  
  # Cart Service
  - job_name: 'cart-service'
    static_configs:
      - targets: ['cart-service:8005']
    metrics_path: '/metrics'
  
  # Payment Service
  - job_name: 'payment-service'
    static_configs:
      - targets: ['payment-service:8006']
    metrics_path: '/metrics'
  
  # Inventory Service
  - job_name: 'inventory-service'
    static_configs:
      - targets: ['inventory-service:8007']
    metrics_path: '/metrics'
  
  # Notification Service
  - job_name: 'notification-service'
    static_configs:
      - targets: ['notification-service:8008']
    metrics_path: '/metrics'
  
  # Review Service
  - job_name: 'review-service'
    static_configs:
      - targets: ['review-service:8009']
    metrics_path: '/metrics'
  
  # PostgreSQL Exporter
  - job_name: 'postgres-exporter'
    static_configs:
      - targets: ['postgres-exporter:9187']
  
  # Redis Exporter
  - job_name: 'redis-exporter'
    static_configs:
      - targets: ['redis-exporter:9121']
  
  # RabbitMQ
  - job_name: 'rabbitmq'
    static_configs:
      - targets: ['rabbitmq:15692']

# Alerting rules
rule_files:
  - 'alerts.yml'

alerting:
  alertmanagers:
    - static_configs:
        - targets: ['alertmanager:9093']
```

### 3.3. Metrics Implementation

```python
# common/metrics/prometheus.py
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response
import time

# Request metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0]
)

http_requests_in_progress = Gauge(
    'http_requests_in_progress',
    'HTTP requests in progress',
    ['method', 'endpoint']
)

# Business metrics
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
    'Number of active users'
)

# Database metrics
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

# Cache metrics
cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits'
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses'
)

# Metrics endpoint
@router.get("/metrics")
async def metrics():
    """
    Expose metrics for Prometheus
    """
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )
```

### 3.4. Metrics Middleware

```python
# common/middleware/metrics_middleware.py
from starlette.middleware.base import BaseHTTPMiddleware
from common.metrics.prometheus import (
    http_requests_total,
    http_request_duration_seconds,
    http_requests_in_progress
)
import time

class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Track HTTP metrics
    """
    
    async def dispatch(self, request, call_next):
        method = request.method
        endpoint = request.url.path
        
        # Track in-progress requests
        http_requests_in_progress.labels(method=method, endpoint=endpoint).inc()
        
        # Track request duration
        start_time = time.time()
        
        try:
            response = await call_next(request)
            status = response.status_code
            
            # Track completed requests
            http_requests_total.labels(
                method=method,
                endpoint=endpoint,
                status=status
            ).inc()
            
            # Track duration
            duration = time.time() - start_time
            http_request_duration_seconds.labels(
                method=method,
                endpoint=endpoint
            ).observe(duration)
            
            return response
        
        finally:
            # Decrement in-progress
            http_requests_in_progress.labels(method=method, endpoint=endpoint).dec()

# Apply middleware
app.add_middleware(MetricsMiddleware)
```

### 3.5. Custom Business Metrics

```python
# In service code
from common.metrics.prometheus import orders_created_total, orders_revenue_total

@router.post("/orders")
async def create_order(data: OrderCreate):
    order = await order_service.create_order(data)
    
    # Track business metrics
    orders_created_total.labels(status="success").inc()
    orders_revenue_total.labels(currency=order.currency).inc(float(order.total))
    
    return order
```

### 3.6. Grafana Dashboard Configuration

```json
// config/grafana/provisioning/dashboards/microservices.json
{
  "dashboard": {
    "title": "Microservices Overview",
    "panels": [
      {
        "title": "Request Rate",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Request Duration (p95)",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Error Rate",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m])"
          }
        ],
        "type": "graph"
      },
      {
        "title": "Orders Created",
        "targets": [
          {
            "expr": "increase(orders_created_total[1h])"
          }
        ],
        "type": "stat"
      },
      {
        "title": "Revenue",
        "targets": [
          {
            "expr": "increase(orders_revenue_total[1h])"
          }
        ],
        "type": "stat"
      },
      {
        "title": "Cache Hit Rate",
        "targets": [
          {
            "expr": "rate(cache_hits_total[5m]) / (rate(cache_hits_total[5m]) + rate(cache_misses_total[5m]))"
          }
        ],
        "type": "gauge"
      }
    ]
  }
}
```

---

## 4. Jaeger (Distributed Tracing)

### 4.1. Docker Compose Setup

```yaml
services:
  jaeger:
    image: jaegertracing/all-in-one:latest
    container_name: jaeger
    ports:
      - "5775:5775/udp"     # Zipkin compact
      - "6831:6831/udp"     # Compact thrift
      - "6832:6832/udp"     # Binary thrift
      - "5778:5778"         # Config
      - "16686:16686"       # Web UI
      - "14268:14268"       # Jaeger collector
      - "14250:14250"       # gRPC
      - "9411:9411"         # Zipkin
    environment:
      - COLLECTOR_ZIPKIN_HOST_PORT=:9411
      - COLLECTOR_OTLP_ENABLED=true
    networks:
      - microservices-network
```

### 4.2. OpenTelemetry Setup

```python
# common/tracing/tracer.py
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor

def setup_tracing(service_name: str, jaeger_host: str = "jaeger", jaeger_port: int = 6831):
    """
    Setup distributed tracing with Jaeger
    """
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
    
    return trace.get_tracer(__name__)

def instrument_app(app, service_name: str):
    """
    Instrument FastAPI app with OpenTelemetry
    """
    # Setup tracing
    setup_tracing(service_name)
    
    # Instrument FastAPI
    FastAPIInstrumentor.instrument_app(app)
    
    # Instrument HTTP client
    HTTPXClientInstrumentor().instrument()
    
    # Instrument SQLAlchemy
    # SQLAlchemyInstrumentor().instrument(engine=engine)
    
    # Instrument Redis
    RedisInstrumentor().instrument()

# Usage in main.py
from common.tracing.tracer import instrument_app

app = FastAPI(title="Order Service")

instrument_app(app, "order-service")
```

### 4.3. Manual Span Creation

```python
# In service code
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

async def process_order(order_id: str):
    # Create span
    with tracer.start_as_current_span("process_order") as span:
        # Add attributes
        span.set_attribute("order.id", order_id)
        span.set_attribute("order.status", "processing")
        
        # Call inventory service
        with tracer.start_as_current_span("check_inventory"):
            available = await inventory_client.check_availability(order_id)
            span.set_attribute("inventory.available", available)
        
        if not available:
            span.set_attribute("order.status", "failed")
            span.add_event("Inventory not available")
            raise Exception("Inventory not available")
        
        # Process payment
        with tracer.start_as_current_span("process_payment"):
            payment_result = await payment_client.process_payment(order_id)
            span.set_attribute("payment.success", payment_result.success)
        
        span.set_attribute("order.status", "completed")
        span.add_event("Order processed successfully")
        
        return True
```

### 4.4. Propagate Trace Context

```python
# Propagate trace context in HTTP headers
from opentelemetry.propagate import inject, extract

# In HTTP client
async def call_service(url: str, data: dict):
    headers = {}
    inject(headers)  # Inject trace context into headers
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=data, headers=headers)
        return response.json()

# In HTTP server middleware
@app.middleware("http")
async def trace_context_middleware(request: Request, call_next):
    # Extract trace context from headers
    ctx = extract(request.headers)
    
    with tracer.start_as_current_span("http_request", context=ctx):
        response = await call_next(request)
        return response
```

---

## 5. Alert Configuration

### 5.1. Prometheus Alerts

```yaml
# config/prometheus/alerts.yml
groups:
  - name: microservices_alerts
    interval: 30s
    rules:
      # High error rate
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "{{ $labels.job }} has error rate above 5% (current: {{ $value }})"
      
      # High latency
      - alert: HighLatency
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High latency detected"
          description: "{{ $labels.job }} p95 latency is above 1s (current: {{ $value }}s)"
      
      # Service down
      - alert: ServiceDown
        expr: up == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Service is down"
          description: "{{ $labels.job }} is down"
      
      # Low cache hit rate
      - alert: LowCacheHitRate
        expr: rate(cache_hits_total[5m]) / (rate(cache_hits_total[5m]) + rate(cache_misses_total[5m])) < 0.7
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Low cache hit rate"
          description: "Cache hit rate is below 70% (current: {{ $value }})"
      
      # Database connection pool exhausted
      - alert: DBConnectionPoolExhausted
        expr: db_connection_pool_in_use / db_connection_pool_size > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Database connection pool near exhaustion"
          description: "{{ $labels.job }} using {{ $value }}% of connection pool"
```

### 5.2. Alertmanager Configuration

```yaml
# config/alertmanager/alertmanager.yml
global:
  resolve_timeout: 5m

route:
  group_by: ['alertname', 'job']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'default'
  routes:
    - match:
        severity: critical
      receiver: 'critical'
    - match:
        severity: warning
      receiver: 'warning'

receivers:
  - name: 'default'
    email_configs:
      - to: 'team@example.com'
        from: 'alertmanager@example.com'
        smarthost: 'smtp.gmail.com:587'
        auth_username: 'alerts@example.com'
        auth_password: 'password'
  
  - name: 'critical'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
        channel: '#critical-alerts'
        title: 'Critical Alert'
        text: '{{ range .Alerts }}{{ .Annotations.summary }}{{ end }}'
    pagerduty_configs:
      - service_key: 'YOUR_PAGERDUTY_KEY'
  
  - name: 'warning'
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
        channel: '#alerts'
        title: 'Warning Alert'
        text: '{{ range .Alerts }}{{ .Annotations.summary }}{{ end }}'

inhibit_rules:
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'job']
```

---

## 6. Observability Best Practices

### 6.1. Logging Best Practices

1. ✅ **Use structured logging (JSON)**
2. ✅ **Include correlation IDs** (trace_id, request_id)
3. ✅ **Log at appropriate levels** (DEBUG, INFO, WARNING, ERROR, CRITICAL)
4. ✅ **Don't log sensitive data** (passwords, tokens, PII)
5. ✅ **Log business events** (order created, payment processed)
6. ✅ **Include context** (user_id, order_id, etc.)
7. ✅ **Use log sampling** for high-volume logs
8. ✅ **Set up log rotation** (prevent disk full)

### 6.2. Metrics Best Practices

1. ✅ **Use appropriate metric types** (Counter, Gauge, Histogram, Summary)
2. ✅ **Add labels sparingly** (high cardinality kills performance)
3. ✅ **Track SLIs** (latency, error rate, throughput)
4. ✅ **Monitor business metrics** (revenue, conversions)
5. ✅ **Set up alerts** for critical metrics
6. ✅ **Create dashboards** for different audiences
7. ✅ **Use consistent naming** for metrics

### 6.3. Tracing Best Practices

1. ✅ **Trace critical paths** (checkout, payment)
2. ✅ **Add meaningful span names** and attributes
3. ✅ **Propagate trace context** across services
4. ✅ **Use sampling** for high-volume traces
5. ✅ **Link traces to logs** with trace_id
6. ✅ **Measure span duration** for performance analysis
7. ✅ **Add events** to spans for important milestones

---

## 7. Observability Dashboard URLs

After deployment:

| Service | URL | Credentials |
|---------|-----|-------------|
| **Kibana** | http://localhost:5601 | - |
| **Prometheus** | http://localhost:9090 | - |
| **Grafana** | http://localhost:3000 | admin / admin123 |
| **Jaeger UI** | http://localhost:16686 | - |

---

## 8. Summary

### Complete Observability Flow

```
User Request → API Gateway
    ↓
[Trace ID generated] → Propagated to all services
    ↓
Each Service:
    - Logs to stdout → Logstash → Elasticsearch → Kibana
    - Exposes /metrics → Prometheus → Grafana
    - Creates spans → Jaeger Collector → Jaeger UI
    ↓
Operations Team:
    - Views logs in Kibana
    - Monitors dashboards in Grafana
    - Traces requests in Jaeger
    - Receives alerts from Alertmanager
```

### Key Benefits

- 🔍 **Debug production issues** với logs & traces
- 📊 **Monitor system health** với metrics & dashboards
- 🚨 **Proactive alerting** trước khi users complain
- 📈 **Track business KPIs** (orders, revenue, etc.)
- 🔗 **Correlate logs, metrics, traces** với trace_id
- 🎯 **Optimize performance** với distributed tracing

