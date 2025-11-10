# Ecommerce Common Library

Shared utilities and libraries used across all microservices.

## Installation

```bash
# From root of monorepo
uv sync

# Or install in a service
cd services/auth
uv add ecommerce-common
```

## Modules

### Cache (`common/cache`)
Redis client with async support for caching and session management.

### Database (`common/database`)
SQLAlchemy base models and session management utilities.

### Events (`common/events`)
Pydantic schemas for events exchanged between services.

### Logging (`common/logging`)
Structured JSON logging with correlation IDs.

### Messaging (`common/messaging`)
RabbitMQ publisher and consumer implementations.

### Metrics (`common/metrics`)
Prometheus metrics exporters and collectors.

### Middleware (`common/middleware`)
FastAPI middleware for logging, metrics, and tracing.

### Resilience (`common/resilience`)
Circuit breaker pattern implementation.

### Storage (`common/storage`)
MinIO client for object storage (S3-compatible).

### Tracing (`common/tracing`)
OpenTelemetry tracing configuration.

## Usage Example

```python
# Import from common library
from common.cache import redis_client
from common.logging import setup_logging
from common.messaging import EventPublisher

# Setup logging
logger = setup_logging("my-service")

# Use Redis
await redis_client.set("key", "value", ttl=3600)

# Publish event
publisher = EventPublisher()
publisher.publish("exchange", "routing_key", event_data)
```

## Development

```bash
# Install dev dependencies
cd common
uv sync --all-extras

# Run tests
uv run pytest

# Format code
uv run black .

# Type check
uv run mypy .
```

