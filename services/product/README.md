# Product Service

Product catalog management microservice.

## Features

- Product CRUD
- Category management
- Product images (MinIO)
- Pricing
- Search & filtering

## Endpoints

- GET /api/products
- POST /api/products
- GET /api/products/{id}
- PUT /api/products/{id}
- DELETE /api/products/{id}
- GET /api/categories

## Setup

```bash
uv sync --all-extras
uv run alembic upgrade head
uv run uvicorn main:app --reload --port 8003
```

