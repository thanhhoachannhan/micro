# Notification Service

Multi-channel notification service.

## Features

- Email notifications (SMTP mock)
- SMS notifications (mock)
- Push notifications (mock)

## Endpoints

- POST /api/notifications/email
- POST /api/notifications/sms

## Setup

```bash
uv sync
uv run uvicorn main:app --reload --port 8008
```

