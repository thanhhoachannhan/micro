# Cart Service

Shopping cart microservice with Redis as primary storage.

## Features

- Add/remove items from cart
- Update quantities
- Calculate totals
- Cart persistence (7 days)
- Apply discount codes

## Endpoints

- GET /api/cart
- POST /api/cart/items
- PUT /api/cart/items/{product_id}
- DELETE /api/cart/items/{product_id}
- DELETE /api/cart

## Setup

```bash
uv sync --all-extras
uv run uvicorn main:app --reload --port 8005
```

