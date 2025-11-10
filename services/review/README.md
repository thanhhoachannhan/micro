# Review Service

Product review and rating microservice.

## Features

- Submit product reviews
- Rate products (1-5 stars)
- List reviews by product
- Average ratings

## Endpoints

- POST /api/reviews
- GET /api/reviews/product/{product_id}
- GET /api/reviews/{id}

## Setup

```bash
uv sync
uv run uvicorn main:app --reload --port 8009
```

