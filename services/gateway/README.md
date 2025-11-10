# API Gateway

Central entry point for all microservices.

## Features

- Request routing to microservices
- JWT authentication
- CORS handling
- Rate limiting
- Load balancing

## Routes

- /api/auth/* → Auth Service (8001)
- /api/users/* → User Service (8002)
- /api/products/* → Product Service (8003)
- /api/orders/* → Order Service (8004)
- /api/cart/* → Cart Service (8005)
- /api/payments/* → Payment Service (8006)
- /api/inventory/* → Inventory Service (8007)
- /api/notifications/* → Notification Service (8008)
- /api/reviews/* → Review Service (8009)

## Setup

```bash
uv sync
uv run uvicorn main:app --reload --port 3000
```

