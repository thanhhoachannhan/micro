# Project Structure & Code Skeleton

## 1. Tổng Quan Cấu Trúc Project

```
ecommerce-microservices/
├── .github/                    # GitHub Actions workflows
│   └── workflows/
│       ├── ci-cd.yml
│       └── tests.yml
├── .md/                        # Documentation
│   ├── architecture-overview.md
│   ├── microservices-breakdown.md
│   ├── inter-service-communication.md
│   ├── auth-design.md
│   ├── data-consistency.md
│   ├── storage-caching.md
│   ├── observability.md
│   ├── deployment.md
│   ├── testing-strategy.md
│   └── project-structure.md
├── common/                     # Shared code across services
│   ├── __init__.py
│   ├── cache/
│   │   └── redis_client.py
│   ├── database/
│   │   ├── base.py
│   │   └── session.py
│   ├── events/
│   │   └── schemas.py
│   ├── logging/
│   │   └── logger.py
│   ├── messaging/
│   │   ├── publisher.py
│   │   └── consumer.py
│   ├── metrics/
│   │   └── prometheus.py
│   ├── middleware/
│   │   ├── logging_middleware.py
│   │   └── metrics_middleware.py
│   ├── resilience/
│   │   └── circuit_breaker.py
│   ├── storage/
│   │   └── minio_client.py
│   └── tracing/
│       └── tracer.py
├── config/                     # Configuration files
│   ├── grafana/
│   │   └── provisioning/
│   ├── logstash/
│   │   └── logstash.conf
│   └── prometheus/
│       ├── prometheus.yml
│       └── alerts.yml
├── e2e/                        # End-to-end tests
│   ├── conftest.py
│   └── test_checkout_flow.py
├── k8s/                        # Kubernetes manifests
│   ├── namespaces/
│   ├── config/
│   ├── secrets/
│   ├── deployments/
│   ├── services/
│   ├── statefulsets/
│   └── ingress/
├── proto/                      # Protocol Buffers definitions
│   ├── auth_service.proto
│   ├── user_service.proto
│   ├── inventory_service.proto
│   └── ...
├── scripts/                    # Utility scripts
│   ├── init_db.sh
│   ├── generate_proto.sh
│   └── seed_data.py
├── services/                   # Microservices
│   ├── gateway/                # API Gateway
│   ├── auth/                   # Auth Service
│   ├── user/                   # User Service
│   ├── product/                # Product Service
│   ├── order/                  # Order Service
│   ├── cart/                   # Cart Service
│   ├── payment/                # Payment Service
│   ├── inventory/              # Inventory Service
│   ├── notification/           # Notification Service
│   └── review/                 # Review Service
├── docker-compose.yml          # Docker Compose for development
├── .env.example                # Environment variables template
├── .gitignore
└── README.md
```

---

## 2. Service Template Structure

Mỗi service có cấu trúc tương tự:

```
services/order/                 # Example: Order Service
├── alembic/                    # Database migrations
│   ├── versions/
│   │   └── 001_initial.py
│   └── env.py
├── api/                        # API layer
│   ├── __init__.py
│   ├── dependencies.py         # FastAPI dependencies
│   └── routes/
│       ├── __init__.py
│       ├── orders.py
│       └── health.py
├── core/                       # Core business logic
│   ├── __init__.py
│   ├── config.py               # Configuration
│   └── security.py             # Security utilities
├── grpc_server/                # gRPC server
│   ├── __init__.py
│   ├── server.py
│   └── servicer.py
├── models/                     # Database models
│   ├── __init__.py
│   ├── order.py
│   └── order_item.py
├── schemas/                    # Pydantic schemas
│   ├── __init__.py
│   ├── order.py
│   └── order_item.py
├── services/                   # Business logic services
│   ├── __init__.py
│   ├── order_service.py
│   └── saga/
│       └── order_saga.py
├── tests/                      # Tests
│   ├── __init__.py
│   ├── conftest.py
│   ├── unit/
│   │   └── test_order_service.py
│   └── integration/
│       └── test_order_api.py
├── utils/                      # Utilities
│   ├── __init__.py
│   ├── validators.py
│   └── formatters.py
├── consumers/                  # Event consumers
│   ├── __init__.py
│   └── payment_consumer.py
├── .python-version             # Python version (3.11)
├── .venv/                      # Virtual environment (gitignore)
├── .env                        # Environment variables (gitignore)
├── .env.example                # Environment template
├── alembic.ini                 # Alembic configuration
├── Dockerfile                  # Docker image
├── main.py                     # FastAPI application entry
├── pyproject.toml              # Dependencies & config (UV/Poetry)
├── uv.lock                     # Lock file (deterministic installs)
└── README.md
```

---

## 3. Code Skeleton Examples

### 3.1. Service Main Entry (main.py)

```python
# services/order/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio

from core.config import settings
from api.routes import orders, health
from common.logging.logger import setup_logging
from common.tracing.tracer import instrument_app
from common.middleware.logging_middleware import LoggingMiddleware
from common.middleware.metrics_middleware import MetricsMiddleware
from database import engine, Base
from consumers.payment_consumer import start_payment_consumer

# Setup logging
logger = setup_logging(settings.SERVICE_NAME, settings.LOG_LEVEL)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info(f"Starting {settings.SERVICE_NAME}...")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Start event consumers
    consumer_task = asyncio.create_task(start_payment_consumer())
    
    # Start gRPC server
    from grpc_server.server import serve_grpc
    grpc_task = asyncio.create_task(serve_grpc())
    
    yield
    
    # Shutdown
    logger.info(f"Shutting down {settings.SERVICE_NAME}...")
    consumer_task.cancel()
    grpc_task.cancel()

# Create FastAPI app
app = FastAPI(
    title=f"{settings.SERVICE_NAME}",
    description="Order management service",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware
app.add_middleware(LoggingMiddleware)
app.add_middleware(MetricsMiddleware)

# Instrument with OpenTelemetry
instrument_app(app, settings.SERVICE_NAME)

# Include routers
app.include_router(health.router, tags=["Health"])
app.include_router(orders.router, prefix="/api", tags=["Orders"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.DEBUG,
        log_config=None  # Use our custom logging
    )
```

### 3.2. Configuration (core/config.py)

```python
# services/order/core/config.py
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # Service
    SERVICE_NAME: str = "order-service"
    PORT: int = 8004
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    
    # Redis
    REDIS_URL: str
    REDIS_MAX_CONNECTIONS: int = 50
    
    # RabbitMQ
    RABBITMQ_URL: str
    
    # Security
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000"]
    
    # gRPC
    GRPC_PORT: int = 50054
    INVENTORY_GRPC_URL: str = "inventory-service:50057"
    PAYMENT_GRPC_URL: str = "payment-service:50056"
    USER_GRPC_URL: str = "user-service:50052"
    
    # Observability
    LOG_LEVEL: str = "INFO"
    JAEGER_HOST: str = "jaeger"
    JAEGER_PORT: int = 6831
    
    # MinIO
    MINIO_ENDPOINT: str = "minio:9000"
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    MINIO_SECURE: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
```

### 3.3. Database Models (models/order.py)

```python
# services/order/models/order.py
from sqlalchemy import Column, String, Numeric, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from database import Base

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_number = Column(String(50), unique=True, nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    
    status = Column(String(50), nullable=False, default="PENDING")
    
    subtotal = Column(Numeric(10, 2), nullable=False)
    tax = Column(Numeric(10, 2), default=0)
    shipping_fee = Column(Numeric(10, 2), default=0)
    discount = Column(Numeric(10, 2), default=0)
    total = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD")
    
    shipping_address = Column(JSON, nullable=False)
    payment_method = Column(String(50))
    payment_status = Column(String(50), default="PENDING")
    
    notes = Column(String)
    metadata = Column(JSON)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    confirmed_at = Column(DateTime)
    shipped_at = Column(DateTime)
    delivered_at = Column(DateTime)
    cancelled_at = Column(DateTime)
    
    # Relationships
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    saga_state = relationship("OrderSagaState", back_populates="order", uselist=False)
    
    def __repr__(self):
        return f"<Order {self.order_number} - {self.status}>"

class OrderItem(Base):
    __tablename__ = "order_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"))
    
    product_id = Column(UUID(as_uuid=True), nullable=False)
    product_variant_id = Column(UUID(as_uuid=True))
    product_name = Column(String(500), nullable=False)
    product_sku = Column(String(100), nullable=False)
    
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    discount = Column(Numeric(10, 2), default=0)
    total = Column(Numeric(10, 2), nullable=False)
    
    product_snapshot = Column(JSON)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    order = relationship("Order", back_populates="items")
    
    def __repr__(self):
        return f"<OrderItem {self.product_name} x{self.quantity}>"
```

### 3.4. Pydantic Schemas (schemas/order.py)

```python
# services/order/schemas/order.py
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict
from datetime import datetime
from decimal import Decimal
from uuid import UUID

class OrderItemCreate(BaseModel):
    product_id: UUID
    product_variant_id: Optional[UUID] = None
    quantity: int = Field(..., gt=0)
    unit_price: Decimal = Field(..., gt=0)
    
    @validator('quantity')
    def validate_quantity(cls, v):
        if v > 100:
            raise ValueError('Quantity cannot exceed 100')
        return v

class OrderItemResponse(BaseModel):
    id: UUID
    product_id: UUID
    product_name: str
    product_sku: str
    quantity: int
    unit_price: Decimal
    total: Decimal
    
    class Config:
        from_attributes = True

class OrderCreate(BaseModel):
    items: List[OrderItemCreate] = Field(..., min_items=1)
    shipping_address: Dict[str, str]
    payment_method: str
    notes: Optional[str] = None
    
    @validator('shipping_address')
    def validate_address(cls, v):
        required_fields = ['street', 'city', 'country']
        for field in required_fields:
            if field not in v:
                raise ValueError(f'Missing required field: {field}')
        return v

class OrderResponse(BaseModel):
    id: UUID
    order_number: str
    user_id: UUID
    status: str
    subtotal: Decimal
    tax: Decimal
    shipping_fee: Decimal
    discount: Decimal
    total: Decimal
    currency: str
    shipping_address: Dict[str, str]
    payment_method: str
    payment_status: str
    items: List[OrderItemResponse]
    created_at: datetime
    
    class Config:
        from_attributes = True

class OrderListResponse(BaseModel):
    orders: List[OrderResponse]
    total: int
    page: int
    page_size: int
```

### 3.5. API Routes (api/routes/orders.py)

```python
# services/order/api/routes/orders.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from api.dependencies import get_db, get_current_user
from schemas.order import OrderCreate, OrderResponse, OrderListResponse
from services.order_service import OrderService

router = APIRouter(prefix="/orders")

@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order_data: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Create a new order
    """
    user_id = current_user["user_id"]
    
    order_service = OrderService(db)
    order = await order_service.create_order_with_saga(user_id, order_data)
    
    return order

@router.get("/", response_model=OrderListResponse)
async def get_user_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get user's orders with pagination
    """
    user_id = current_user["user_id"]
    
    order_service = OrderService(db)
    orders, total = await order_service.get_user_orders(user_id, page, page_size)
    
    return OrderListResponse(
        orders=orders,
        total=total,
        page=page,
        page_size=page_size
    )

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get order by ID
    """
    order_service = OrderService(db)
    order = await order_service.get_order(str(order_id))
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Check ownership
    if str(order.user_id) != current_user["user_id"] and "ADMIN" not in current_user["roles"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return order

@router.post("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Cancel order
    """
    order_service = OrderService(db)
    order = await order_service.cancel_order(str(order_id), current_user["user_id"])
    
    return order
```

### 3.6. Business Logic Service (services/order_service.py)

```python
# services/order/services/order_service.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Tuple
from decimal import Decimal
import logging

from models.order import Order, OrderItem
from schemas.order import OrderCreate
from services.saga.order_saga import OrderSaga
from common.messaging.publisher import publisher
from common.events.schemas import OrderCreatedEvent

logger = logging.getLogger(__name__)

class OrderService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_order_with_saga(self, user_id: str, order_data: OrderCreate) -> Order:
        """
        Create order using saga pattern
        """
        # Calculate totals
        subtotal = sum(
            item.quantity * item.unit_price 
            for item in order_data.items
        )
        
        tax = subtotal * Decimal("0.1")  # 10% tax
        shipping_fee = Decimal("5.00")
        total = subtotal + tax + shipping_fee
        
        # Generate order number
        order_number = f"ORD-{int(time.time())}-{uuid.uuid4().hex[:6].upper()}"
        
        # Create order
        order = Order(
            order_number=order_number,
            user_id=user_id,
            status="PENDING",
            subtotal=subtotal,
            tax=tax,
            shipping_fee=shipping_fee,
            total=total,
            shipping_address=order_data.shipping_address,
            payment_method=order_data.payment_method,
            notes=order_data.notes
        )
        
        # Create order items
        for item_data in order_data.items:
            item = OrderItem(
                product_id=item_data.product_id,
                product_variant_id=item_data.product_variant_id,
                product_name="",  # Fetched from product service
                product_sku="",
                quantity=item_data.quantity,
                unit_price=item_data.unit_price,
                total=item_data.quantity * item_data.unit_price
            )
            order.items.append(item)
        
        # Save order
        self.db.add(order)
        await self.db.commit()
        await self.db.refresh(order)
        
        # Start saga
        saga = OrderSaga(order.id, order_data, self.db)
        success = await saga.execute()
        
        if not success:
            raise Exception("Order saga failed")
        
        return order
    
    async def get_order(self, order_id: str) -> Order:
        """
        Get order by ID
        """
        stmt = select(Order).where(Order.id == order_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_orders(
        self,
        user_id: str,
        page: int,
        page_size: int
    ) -> Tuple[List[Order], int]:
        """
        Get user's orders with pagination
        """
        # Count total
        count_stmt = select(func.count()).select_from(Order).where(Order.user_id == user_id)
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar()
        
        # Get orders
        stmt = (
            select(Order)
            .where(Order.user_id == user_id)
            .order_by(Order.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.db.execute(stmt)
        orders = result.scalars().all()
        
        return orders, total
    
    async def cancel_order(self, order_id: str, user_id: str) -> Order:
        """
        Cancel order
        """
        order = await self.get_order(order_id)
        
        if not order:
            raise ValueError("Order not found")
        
        if str(order.user_id) != user_id:
            raise ValueError("Not authorized")
        
        if order.status not in ["PENDING", "CONFIRMED"]:
            raise ValueError("Cannot cancel order in current status")
        
        order.status = "CANCELLED"
        order.cancelled_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(order)
        
        # Publish event
        event = OrderCancelledEvent(order_id=str(order.id))
        publisher.publish("order.events", "order.cancelled", event)
        
        return order
```

### 3.7. Health Check Routes (api/routes/health.py)

```python
# services/order/api/routes/health.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from api.dependencies import get_db
from common.cache.redis_client import redis_client

router = APIRouter()

@router.get("/health")
async def health_check():
    """
    Basic health check
    """
    return {
        "status": "healthy",
        "service": "order-service"
    }

@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """
    Readiness check (includes dependencies)
    """
    checks = {
        "database": False,
        "redis": False
    }
    
    # Check database
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = True
    except:
        pass
    
    # Check Redis
    try:
        await redis_client.exists("health_check")
        checks["redis"] = True
    except:
        pass
    
    all_healthy = all(checks.values())
    
    return {
        "status": "ready" if all_healthy else "not_ready",
        "checks": checks
    }
```

### 3.8. Dependencies (api/dependencies.py)

```python
# services/order/api/dependencies.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
import jwt

from database import get_db_session
from core.config import settings

security = HTTPBearer()

async def get_db():
    """
    Database dependency
    """
    async for session in get_db_session():
        yield session

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    Get current user from JWT token
    """
    token = credentials.credentials
    
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
```

### 3.9. Database Connection (database.py)

```python
# services/order/database.py
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from core.config import settings

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_pre_ping=True
)

# Create session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Base class for models
Base = declarative_base()

async def get_db_session():
    """
    Get database session
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
```

### 3.10. Dependencies (pyproject.toml)

**Recommended: Use UV for dependency management** (see [Python Environment Setup](./12-python-environment-setup.md))

```toml
# services/order/pyproject.toml
[project]
name = "order-service"
version = "0.1.0"
description = "Order management microservice"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    # FastAPI
    "fastapi>=0.104.1",
    "uvicorn[standard]>=0.24.0",
    "python-multipart>=0.0.6",
    
    # Database
    "sqlalchemy>=2.0.23",
    "asyncpg>=0.29.0",
    "alembic>=1.12.1",
    
    # Redis & Message Queue
    "redis[hiredis]>=5.0.1",
    "pika>=1.3.2",
    
    # Authentication
    "pyjwt>=2.8.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    
    # Validation
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "email-validator>=2.1.0",
    
    # HTTP Client
    "httpx>=0.25.2",
    
    # gRPC
    "grpcio>=1.60.0",
    "grpcio-tools>=1.60.0",
    
    # Observability
    "opentelemetry-api>=1.21.0",
    "opentelemetry-sdk>=1.21.0",
    "opentelemetry-instrumentation-fastapi>=0.42b0",
    "opentelemetry-instrumentation-httpx>=0.42b0",
    "opentelemetry-instrumentation-sqlalchemy>=0.42b0",
    "opentelemetry-instrumentation-redis>=0.42b0",
    "opentelemetry-exporter-jaeger>=1.21.0",
    "prometheus-client>=0.19.0",
    
    # Utilities
    "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = [
    # Testing
    "pytest>=7.4.3",
    "pytest-asyncio>=0.21.1",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.12.0",
    
    # Linting & Formatting
    "black>=23.12.0",
    "flake8>=6.1.0",
    "mypy>=1.7.1",
    "isort>=5.13.2",
]

[tool.uv]
dev-dependencies = [
    "pytest>=7.4.3",
    "pytest-asyncio>=0.21.1",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.12.0",
    "black>=23.12.0",
    "flake8>=6.1.0",
    "mypy>=1.7.1",
    "isort>=5.13.2",
]

[tool.black]
line-length = 100
target-version = ['py311']

[tool.isort]
profile = "black"
line_length = 100

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = false

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
addopts = "-v --cov=. --cov-report=term-missing"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

**UV Commands:**
```bash
# Install dependencies
uv sync

# Install with dev dependencies
uv sync --all-extras

# Add new dependency
uv add package-name

# Add dev dependency
uv add --dev pytest

# Run application
uv run uvicorn main:app --reload

# Run tests
uv run pytest
```

### 3.11. Dockerfile (with UV)

**Option 1: Simple Dockerfile with UV**

```dockerfile
# services/order/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Set environment variables
ENV UV_SYSTEM_PYTHON=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies (production only, no dev)
RUN uv sync --frozen --no-dev

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose ports
EXPOSE 8004 50054

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8004/health || exit 1

# Run migrations and start server
CMD ["sh", "-c", "alembic upgrade head && uv run uvicorn main:app --host 0.0.0.0 --port 8004"]
```

**Option 2: Multi-stage Build (Optimized - Recommended)**

```dockerfile
# services/order/Dockerfile.optimized
# Stage 1: Builder
FROM python:3.11-slim AS builder

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Create venv and install dependencies
RUN uv venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH"
RUN uv sync --frozen --no-dev

# Stage 2: Runtime
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy venv from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY . .

# Set PATH
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose ports
EXPOSE 8004 50054

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8004/health || exit 1

# Run migrations and start server
CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8004"]
```

**Benefits of UV in Docker:**
- ⚡ 10x faster build times
- 🔒 Deterministic builds (uv.lock)
- 📦 Smaller image size (multi-stage)
- 🚀 Better caching layers

---

## 4. Shared Common Library

### 4.1. Folder Structure

```
common/
├── __init__.py
├── cache/
│   ├── __init__.py
│   └── redis_client.py
├── database/
│   ├── __init__.py
│   ├── base.py
│   └── session.py
├── events/
│   ├── __init__.py
│   └── schemas.py
├── logging/
│   ├── __init__.py
│   └── logger.py
├── messaging/
│   ├── __init__.py
│   ├── publisher.py
│   └── consumer.py
├── metrics/
│   ├── __init__.py
│   └── prometheus.py
├── middleware/
│   ├── __init__.py
│   ├── logging_middleware.py
│   └── metrics_middleware.py
├── resilience/
│   ├── __init__.py
│   └── circuit_breaker.py
├── storage/
│   ├── __init__.py
│   └── minio_client.py
├── tracing/
│   ├── __init__.py
│   └── tracer.py
└── requirements.txt
```

---

## 5. Scripts

### 5.1. Initialize Databases

```bash
#!/bin/bash
# scripts/init_db.sh

set -e

SERVICES=("auth" "user" "product" "order" "cart" "payment" "inventory" "notification" "review")

for service in "${SERVICES[@]}"; do
    echo "Initializing database for $service service..."
    docker-compose exec postgres-$service psql -U postgres -c "CREATE DATABASE ${service}_db;"
    
    echo "Running migrations for $service service..."
    docker-compose exec $service-service alembic upgrade head
done

echo "All databases initialized successfully!"
```

### 5.2. Generate gRPC Code

```bash
#!/bin/bash
# scripts/generate_proto.sh

set -e

PROTO_DIR="proto"
OUTPUT_DIR="services"

# Generate for each service
for proto_file in $PROTO_DIR/*.proto; do
    service_name=$(basename $proto_file .proto | sed 's/_service//')
    
    echo "Generating gRPC code for $service_name..."
    
    python -m grpc_tools.protoc \
        -I$PROTO_DIR \
        --python_out=$OUTPUT_DIR/$service_name \
        --grpc_python_out=$OUTPUT_DIR/$service_name \
        $proto_file
done

echo "gRPC code generation complete!"
```

### 5.3. Seed Data

```python
# scripts/seed_data.py
import asyncio
import asyncpg
from faker import Faker

fake = Faker()

async def seed_users():
    conn = await asyncpg.connect('postgresql://postgres:postgres123@localhost:5433/user_db')
    
    for _ in range(100):
        await conn.execute('''
            INSERT INTO user_profiles (user_id, first_name, last_name, phone)
            VALUES ($1, $2, $3, $4)
        ''', fake.uuid4(), fake.first_name(), fake.last_name(), fake.phone_number())
    
    await conn.close()
    print("Users seeded!")

async def seed_products():
    conn = await asyncpg.connect('postgresql://postgres:postgres123@localhost:5434/product_db')
    
    categories = ["Electronics", "Clothing", "Books", "Home & Garden"]
    
    for category in categories:
        cat_id = fake.uuid4()
        await conn.execute('''
            INSERT INTO categories (id, name, slug)
            VALUES ($1, $2, $3)
        ''', cat_id, category, category.lower().replace(" ", "-"))
        
        for _ in range(25):
            await conn.execute('''
                INSERT INTO products (id, category_id, name, slug, description, base_price, sku, seller_id)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            ''', fake.uuid4(), cat_id, fake.catch_phrase(), fake.slug(), 
                fake.text(), fake.random_number(digits=3), fake.ean(), fake.uuid4())
    
    await conn.close()
    print("Products seeded!")

async def main():
    await seed_users()
    await seed_products()
    print("All data seeded successfully!")

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 6. Environment Variables

### 6.1. .env.example

```bash
# .env.example

# Service
SERVICE_NAME=order-service
PORT=8004
DEBUG=false

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres123@postgres-order:5432/order_db
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis
REDIS_URL=redis://:redispass123@redis:6379/3
REDIS_MAX_CONNECTIONS=50

# RabbitMQ
RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/

# Security
JWT_SECRET_KEY=your-super-secret-key-change-this-in-production
JWT_ALGORITHM=HS256

# CORS
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000

# gRPC
GRPC_PORT=50054
INVENTORY_GRPC_URL=inventory-service:50057
PAYMENT_GRPC_URL=payment-service:50056
USER_GRPC_URL=user-service:50052

# Observability
LOG_LEVEL=INFO
JAEGER_HOST=jaeger
JAEGER_PORT=6831

# MinIO
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin123
MINIO_SECURE=false
```

---

## 7. Getting Started

### 7.1. Development Setup

```bash
# Clone repository
git clone https://github.com/yourorg/ecommerce-microservices.git
cd ecommerce-microservices

# Copy environment files
for service in services/*; do
    cp $service/.env.example $service/.env
done

# Start infrastructure
docker-compose up -d postgres-* redis rabbitmq minio elasticsearch

# Wait for services to be ready
sleep 30

# Initialize databases
./scripts/init_db.sh

# Generate gRPC code
./scripts/generate_proto.sh

# Start services
docker-compose up -d

# Seed data (optional)
python scripts/seed_data.py

# View logs
docker-compose logs -f
```

### 7.2. Accessing Services

| Service | URL | Docs |
|---------|-----|------|
| API Gateway | http://localhost:8000 | http://localhost:8000/docs |
| Auth Service | http://localhost:8001 | http://localhost:8001/docs |
| User Service | http://localhost:8002 | http://localhost:8002/docs |
| Product Service | http://localhost:8003 | http://localhost:8003/docs |
| Order Service | http://localhost:8004 | http://localhost:8004/docs |
| Cart Service | http://localhost:8005 | http://localhost:8005/docs |
| Payment Service | http://localhost:8006 | http://localhost:8006/docs |
| Inventory Service | http://localhost:8007 | http://localhost:8007/docs |
| Notification Service | http://localhost:8008 | http://localhost:8008/docs |
| Review Service | http://localhost:8009 | http://localhost:8009/docs |
| Kibana | http://localhost:5601 | - |
| Grafana | http://localhost:3000 | admin/admin123 |
| Prometheus | http://localhost:9090 | - |
| Jaeger | http://localhost:16686 | - |
| RabbitMQ | http://localhost:15672 | rabbitmq/rabbitmq123 |
| MinIO Console | http://localhost:9001 | minioadmin/minioadmin123 |

---

## 8. Next Steps

### 8.1. Development Workflow

1. **Create feature branch**: `git checkout -b feature/my-feature`
2. **Develop locally**: Use Docker Compose
3. **Write tests**: Unit, integration, E2E
4. **Run tests**: `pytest`
5. **Check coverage**: `pytest --cov`
6. **Lint code**: `black . && flake8 . && mypy .`
7. **Commit changes**: `git commit -m "Add feature"`
8. **Push & create PR**: `git push origin feature/my-feature`
9. **CI/CD runs**: Automated tests & deployment
10. **Merge**: After approval

### 8.2. Production Deployment

See `deployment.md` for Kubernetes deployment guide.

---

## 9. Summary

Hệ thống đã được thiết kế với:

✅ **Microservices Architecture**: 10 independent services
✅ **Database per Service**: Isolated data stores
✅ **Event-Driven Communication**: RabbitMQ
✅ **High-Performance RPC**: gRPC
✅ **Distributed Tracing**: Jaeger
✅ **Centralized Logging**: ELK Stack
✅ **Metrics & Monitoring**: Prometheus + Grafana
✅ **Object Storage**: MinIO (S3-compatible)
✅ **Caching**: Redis
✅ **Authentication**: JWT
✅ **Data Consistency**: Saga Pattern
✅ **Testing**: Unit, Integration, E2E
✅ **CI/CD**: GitHub Actions
✅ **Containerization**: Docker
✅ **Orchestration**: Docker Compose + Kubernetes

**Project sẵn sàng để bắt đầu development!** 🚀

