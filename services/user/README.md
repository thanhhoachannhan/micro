# User Service

User profile management microservice.

## Features

- User profile management (CRUD)
- Address management
- Wishlist
- User preferences
- Avatar upload (MinIO)

## Setup

```bash
uv sync --all-extras
uv run alembic upgrade head
uv run uvicorn main:app --reload --port 8002
```

## API Endpoints

- GET /api/users/{user_id}
- PUT /api/users/{user_id}
- POST /api/users/{user_id}/avatar
- GET /api/users/{user_id}/addresses
- POST /api/users/{user_id}/addresses

## Testing

```bash
uv run pytest
```

