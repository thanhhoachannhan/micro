# Inventory Service

Stock management microservice.

## Features

- Track stock levels
- Reserve/release stock
- Low stock alerts

## Endpoints

- GET /api/inventory/{product_id}
- PUT /api/inventory/{product_id}/reserve
- PUT /api/inventory/{product_id}/release

## Setup

```bash
uv sync --all-extras
uv run uvicorn main:app --reload --port 8007
```

