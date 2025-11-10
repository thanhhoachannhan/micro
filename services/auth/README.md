# Auth Service

Authentication & Authorization microservice for e-commerce platform.

## Features

- User registration with email validation
- User login with JWT tokens
- Access token + Refresh token flow
- Role-Based Access Control (RBAC)
- Password hashing with bcrypt
- Token refresh mechanism

## Setup

```bash
# Install dependencies
uv sync --all-extras

# Run database migrations
uv run alembic upgrade head

# Start development server
uv run uvicorn main:app --reload --port 8001
```

## API Endpoints

- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `POST /api/auth/refresh` - Refresh access token
- `GET /api/auth/me` - Get current user
- `GET /health` - Health check
- `GET /ready` - Readiness check

## Environment Variables

See `.env` file for configuration.

## Testing

```bash
# Run tests
uv run pytest

# With coverage
uv run pytest --cov=.
```
