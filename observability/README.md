# Observability Stack

Complete observability solution for microservices: logging, metrics, and tracing.

## Components

### 1. ELK Stack (Logging)
- **Elasticsearch** (9200) - Log storage and search
- **Logstash** (5044, 8080) - Log processing and aggregation
- **Kibana** (5601) - Log visualization and analysis

### 2. Prometheus & Grafana (Metrics)
- **Prometheus** (9090) - Metrics collection and storage
- **Grafana** (3001) - Metrics visualization and dashboards

### 3. Jaeger (Tracing)
- **Jaeger** (16686) - Distributed tracing UI
- OTLP receiver enabled for OpenTelemetry

## Quick Start

### 1. Start Observability Stack

```bash
# Create network if not exists
docker network create microservices

# Start all observability services
docker-compose -f docker-compose.observability.yml up -d

# Check status
docker-compose -f docker-compose.observability.yml ps
```

### 2. Access UIs

- **Kibana** (Logs): http://localhost:5601
- **Grafana** (Metrics): http://localhost:3001
  - Username: `admin`
  - Password: `admin123`
- **Prometheus**: http://localhost:9090
- **Jaeger** (Tracing): http://localhost:16686

### 3. Configure Services

Services need to send logs/metrics/traces to observability stack:

**Logging (to Logstash):**
```python
# Services already configured with structured JSON logging
# Logs automatically include: timestamp, level, service_name, correlation_id
```

**Metrics (to Prometheus):**
```python
# Add to each service's main.py:
from common.metrics.prometheus import setup_metrics

app = FastAPI()
setup_metrics(app)  # Exposes /metrics endpoint
```

**Tracing (to Jaeger):**
```python
# Add to each service's main.py:
from common.tracing.tracer import setup_tracing

setup_tracing("service-name", "localhost", 6831)
```

## Kibana Setup

### 1. Create Index Pattern

1. Go to Kibana → Stack Management → Index Patterns
2. Create pattern: `logs-*`
3. Select time field: `@timestamp`
4. Click "Create index pattern"

### 2. Explore Logs

1. Go to Kibana → Discover
2. Select `logs-*` index pattern
3. Filter by service: `service_name: "auth-service"`

### 3. Common Queries

```
# All errors
level: "ERROR"

# Specific service
service_name: "auth-service"

# Slow requests (>1s)
duration: >1000

# By correlation ID
correlation_id: "abc-123"
```

## Grafana Setup

### 1. Default Dashboards

Grafana automatically loads:
- Prometheus datasource
- Elasticsearch datasource
- Jaeger datasource

### 2. Create Dashboard

1. Go to Grafana → Dashboards → New Dashboard
2. Add panel
3. Select Prometheus datasource
4. Query examples:

```promql
# Request rate
rate(http_requests_total[5m])

# Error rate
rate(http_requests_total{status=~"5.."}[5m])

# Response time (p95)
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Active requests
http_requests_in_progress
```

## Prometheus Queries

### Service Health

```promql
# Services up/down
up

# Request rate per service
sum(rate(http_requests_total[5m])) by (service)

# Error rate per service
sum(rate(http_requests_total{status=~"5.."}[5m])) by (service)
```

### Performance

```promql
# 95th percentile latency
histogram_quantile(0.95, 
  sum(rate(http_request_duration_seconds_bucket[5m])) by (le, service)
)

# Average response time
rate(http_request_duration_seconds_sum[5m]) / 
rate(http_request_duration_seconds_count[5m])
```

### Resources

```promql
# CPU usage (if exposed)
process_cpu_seconds_total

# Memory usage
process_resident_memory_bytes
```

## Jaeger Tracing

### Enable Tracing in Services

Each service needs OpenTelemetry instrumentation:

```python
from common.tracing.tracer import setup_tracing

# In main.py
setup_tracing(
    service_name="auth-service",
    jaeger_host="localhost",
    jaeger_port=6831
)
```

### View Traces

1. Go to Jaeger UI: http://localhost:16686
2. Select service from dropdown
3. Click "Find Traces"
4. Click on trace to see detailed span view

### Trace Features

- **Service dependencies**: See service interaction graph
- **Trace timeline**: View request flow across services
- **Error tracking**: Find failed requests
- **Performance analysis**: Identify slow operations

## Alerts (Future)

### Prometheus Alerts

Create `observability/prometheus/alerts/rules.yml`:

```yaml
groups:
  - name: microservices
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
```

### Elasticsearch Watchers

Configure in Kibana → Stack Management → Watcher

## Troubleshooting

### Elasticsearch

```bash
# Check cluster health
curl http://localhost:9200/_cluster/health

# List indices
curl http://localhost:9200/_cat/indices?v

# Delete old indices
curl -X DELETE http://localhost:9200/logs-2024.01.01
```

### Logstash

```bash
# Check pipeline
curl http://localhost:9600/_node/stats/pipelines?pretty

# Test configuration
docker exec logstash bin/logstash --config.test_and_exit
```

### Prometheus

```bash
# Check targets
curl http://localhost:9090/api/v1/targets

# Query metrics
curl 'http://localhost:9090/api/v1/query?query=up'
```

## Performance Tuning

### Elasticsearch

- Adjust heap size: `ES_JAVA_OPTS=-Xms1g -Xmx1g`
- Set index lifecycle policies for automatic cleanup
- Use index templates for field mappings

### Prometheus

- Increase retention: `--storage.tsdb.retention.time=30d`
- Adjust scrape interval based on needs
- Use recording rules for complex queries

## Best Practices

1. **Structured Logging**: Always use JSON format with correlation IDs
2. **Metric Naming**: Follow Prometheus naming conventions
3. **Trace Sampling**: Sample traces in production (e.g., 10%)
4. **Index Rotation**: Rotate Elasticsearch indices daily
5. **Retention Policy**: Keep logs for 7-30 days depending on needs
6. **Dashboards**: Create service-specific dashboards
7. **Alerts**: Set up alerts for critical metrics

## Next Steps

1. Enable metrics endpoints in all services
2. Add OpenTelemetry tracing
3. Create custom Grafana dashboards
4. Set up alerting rules
5. Configure log rotation and retention
6. Add more exporters (PostgreSQL, Redis)

