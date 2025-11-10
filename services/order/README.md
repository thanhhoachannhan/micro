# Order Service

Order management with Saga pattern for distributed transactions.

## Features

- Order creation with validation
- Order status tracking
- Saga orchestration (order → payment → inventory)
- Order history
- Order cancellation

## Endpoints

- POST /api/orders - Create order
- GET /api/orders/{id} - Get order
- GET /api/orders - List user orders
- POST /api/orders/{id}/cancel - Cancel order

## Saga Flow

1. Order created (PENDING)
2. Inventory reserved
3. Payment processed
4. Order confirmed
5. Notifications sent

If any step fails → Compensation (rollback)

## Setup

```bash
uv sync --all-extras
uv run alembic upgrade head
uv run uvicorn main:app --reload --port 8004
```

