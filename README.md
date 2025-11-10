# E-Commerce Microservices Platform

Modern e-commerce platform built with microservices architecture using FastAPI, PostgreSQL, Redis, RabbitMQ, and more.

## 🎯 Overview

A production-ready e-commerce platform featuring:
- **10 Microservices**: Auth, User, Product, Order, Cart, Payment, Inventory, Notification, Review, Search
- **Event-Driven Architecture**: Using RabbitMQ for async communication
- **High Performance**: gRPC for internal service communication
- **Complete Observability**: ELK Stack + Prometheus + Grafana + Jaeger
- **Containerized**: Docker + Docker Compose for development, Kubernetes for production

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- UV (Python package manager)
- Python 3.11+
- Git

### Installation

```bash
# Install UV
curl -LsSf https://astral.sh/uv/install.sh | sh  # Linux/macOS
# OR
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"  # Windows

# Clone repository
git clone <your-repo-url>
cd micro

# Start infrastructure
docker-compose up -d

# Setup a service (example: auth service)
cd services/auth
uv sync --all-extras
uv run uvicorn main:app --reload
```

## 📁 Project Structure

```
micro/
├── .md/                    # Documentation
│   ├── docs/              # Architecture & design docs
│   ├── tasks/             # Implementation tasks
│   └── logs/              # Deployment diary
├── services/              # Microservices
│   ├── auth/             # Authentication service
│   ├── user/             # User management
│   ├── product/          # Product catalog
│   ├── order/            # Order management
│   ├── cart/             # Shopping cart
│   ├── payment/          # Payment processing
│   ├── inventory/        # Inventory management
│   ├── notification/     # Notifications
│   ├── review/           # Product reviews
│   └── gateway/          # API Gateway
├── common/                # Shared libraries
├── config/                # Configuration files
├── proto/                 # Protocol Buffers
├── scripts/               # Utility scripts
├── e2e/                   # End-to-end tests
└── k8s/                   # Kubernetes manifests
```

## 📚 Documentation

Complete documentation is available in the `.md/docs/` directory:

1. [README](./md/docs/01-README.md) - Documentation index
2. [Architecture Overview](./md/docs/02-architecture-overview.md)
3. [Microservices Breakdown](./md/docs/03-microservices-breakdown.md)
4. [Inter-Service Communication](./md/docs/04-inter-service-communication.md)
5. [Authentication & Authorization](./md/docs/05-auth-design.md)
6. [Data Consistency](./md/docs/06-data-consistency.md)
7. [Storage & Caching](./md/docs/07-storage-caching.md)
8. [Observability](./md/docs/08-observability.md)
9. [Deployment](./md/docs/09-deployment.md)
10. [Testing Strategy](./md/docs/10-testing-strategy.md)
11. [Project Structure](./md/docs/11-project-structure.md)
12. [Python Environment Setup](./md/docs/12-python-environment-setup.md)

## 🛠️ Technology Stack

- **Backend**: FastAPI, Python 3.11+
- **Databases**: PostgreSQL (per service)
- **Cache**: Redis
- **Message Broker**: RabbitMQ
- **Object Storage**: MinIO
- **RPC**: gRPC
- **Observability**: ELK Stack, Prometheus, Grafana, Jaeger
- **Container**: Docker, Kubernetes
- **Testing**: pytest, Playwright
- **Package Management**: UV

## 🧪 Testing

```bash
# Run unit tests
uv run pytest tests/unit

# Run integration tests
uv run pytest tests/integration

# Run E2E tests
uv run pytest e2e/

# Run with coverage
uv run pytest --cov=. --cov-report=html
```

## 📊 Services

| Service | Port | Description |
|---------|------|-------------|
| API Gateway | 8000 | Entry point for all requests |
| Auth Service | 8001 | Authentication & authorization |
| User Service | 8002 | User profile management |
| Product Service | 8003 | Product catalog |
| Order Service | 8004 | Order processing |
| Cart Service | 8005 | Shopping cart |
| Payment Service | 8006 | Payment processing |
| Inventory Service | 8007 | Inventory management |
| Notification Service | 8008 | Notifications |
| Review Service | 8009 | Product reviews |

## 🔗 Monitoring & Observability

- **Kibana**: http://localhost:5601
- **Grafana**: http://localhost:3000 (admin/admin123)
- **Prometheus**: http://localhost:9090
- **Jaeger**: http://localhost:16686
- **RabbitMQ**: http://localhost:15672 (rabbitmq/rabbitmq123)
- **MinIO**: http://localhost:9001 (minioadmin/minioadmin123)

## 🤝 Contributing

1. Read the documentation in `.md/docs/`
2. Check implementation tasks in `.md/tasks/`
3. Follow the coding standards (PEP 8)
4. Write tests (aim for >80% coverage)
5. Run linters before commit
6. Create PR with clear description

## 📝 License

MIT License - See LICENSE file for details

## 👥 Team

Built with ❤️ by the development team

---

**Status**: 🚧 In Active Development

**Started**: November 10, 2024

