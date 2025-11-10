# Payment Service

Payment processing microservice (Stripe mock for development).

## Features

- Payment processing
- Payment status tracking
- Refund support
- Transaction history

## Endpoints

- POST /api/payments/process
- GET /api/payments/{id}
- POST /api/payments/{id}/refund

## Setup

```bash
uv sync --all-extras
uv run uvicorn main:app --reload --port 8006
```

