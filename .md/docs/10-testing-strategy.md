# Testing Strategy

## 1. Testing Pyramid

```
                    ┌──────────────┐
                    │     E2E      │  (10% - Playwright)
                    │   Tests      │  
                ┌───┴──────────────┴───┐
                │   Integration Tests  │  (30% - FastAPI TestClient)
                │                      │
            ┌───┴──────────────────────┴───┐
            │       Unit Tests             │  (60% - pytest)
            │                              │
            └──────────────────────────────┘
```

**Philosophy**:
- **70% Unit Tests**: Fast, isolated, test business logic
- **20% Integration Tests**: Test service interactions, database, cache
- **10% E2E Tests**: Test complete user workflows

---

## 2. Unit Testing

### 2.1. Setup

```python
# services/order/tests/conftest.py
import pytest
import asyncio
from typing import AsyncGenerator
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from main import app
from database import Base, get_db

# Test database URL
TEST_DATABASE_URL = "postgresql+asyncpg://postgres:postgres123@localhost:5432/order_test_db"

# Create async engine
test_engine = create_async_engine(TEST_DATABASE_URL, echo=True)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create database session for tests"""
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Create session
    async with TestSessionLocal() as session:
        yield session
    
    # Drop tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create test client"""
    # Override database dependency
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Create client
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    
    # Clear overrides
    app.dependency_overrides.clear()

@pytest.fixture
def mock_redis(monkeypatch):
    """Mock Redis client"""
    class MockRedis:
        def __init__(self):
            self.data = {}
        
        async def get(self, key):
            return self.data.get(key)
        
        async def set(self, key, value, ex=None):
            self.data[key] = value
        
        async def delete(self, key):
            self.data.pop(key, None)
    
    mock = MockRedis()
    monkeypatch.setattr("services.cache.redis_client", mock)
    return mock

@pytest.fixture
def mock_rabbitmq(monkeypatch):
    """Mock RabbitMQ publisher"""
    published_events = []
    
    def mock_publish(exchange, routing_key, event):
        published_events.append({
            "exchange": exchange,
            "routing_key": routing_key,
            "event": event
        })
    
    monkeypatch.setattr("services.messaging.publisher.publish", mock_publish)
    return published_events
```

### 2.2. Unit Test Examples

```python
# services/order/tests/test_order_service.py
import pytest
from uuid import uuid4
from decimal import Decimal
from services.order_service import OrderService
from models import Order, OrderItem
from schemas import OrderCreate, OrderItemCreate

@pytest.mark.asyncio
async def test_create_order_success(db_session, mock_redis, mock_rabbitmq):
    """Test successful order creation"""
    # Arrange
    user_id = str(uuid4())
    order_data = OrderCreate(
        items=[
            OrderItemCreate(
                product_id=str(uuid4()),
                quantity=2,
                unit_price=Decimal("10.00")
            )
        ],
        shipping_address={
            "street": "123 Main St",
            "city": "Test City",
            "country": "Test Country"
        },
        payment_method="CREDIT_CARD"
    )
    
    order_service = OrderService(db_session)
    
    # Act
    order = await order_service.create_order(user_id, order_data)
    
    # Assert
    assert order.id is not None
    assert order.user_id == user_id
    assert order.status == "PENDING"
    assert len(order.items) == 1
    assert order.total == Decimal("20.00")
    
    # Verify event was published
    assert len(mock_rabbitmq) == 1
    assert mock_rabbitmq[0]["routing_key"] == "order.created"

@pytest.mark.asyncio
async def test_calculate_order_total():
    """Test order total calculation"""
    # Arrange
    items = [
        OrderItem(quantity=2, unit_price=Decimal("10.00")),
        OrderItem(quantity=1, unit_price=Decimal("15.50"))
    ]
    
    # Act
    total = sum(item.quantity * item.unit_price for item in items)
    
    # Assert
    assert total == Decimal("35.50")

@pytest.mark.asyncio
async def test_create_order_invalid_items(db_session):
    """Test order creation with invalid items"""
    # Arrange
    user_id = str(uuid4())
    order_data = OrderCreate(
        items=[],  # Empty items
        shipping_address={},
        payment_method="CREDIT_CARD"
    )
    
    order_service = OrderService(db_session)
    
    # Act & Assert
    with pytest.raises(ValueError, match="Order must have at least one item"):
        await order_service.create_order(user_id, order_data)

@pytest.mark.asyncio
async def test_get_order_by_id(db_session):
    """Test get order by ID"""
    # Arrange
    order = Order(
        user_id=str(uuid4()),
        status="PENDING",
        total=Decimal("100.00")
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    
    order_service = OrderService(db_session)
    
    # Act
    fetched_order = await order_service.get_order(str(order.id))
    
    # Assert
    assert fetched_order is not None
    assert fetched_order.id == order.id
    assert fetched_order.status == "PENDING"

@pytest.mark.asyncio
async def test_get_nonexistent_order(db_session):
    """Test get non-existent order"""
    # Arrange
    order_service = OrderService(db_session)
    fake_id = str(uuid4())
    
    # Act
    order = await order_service.get_order(fake_id)
    
    # Assert
    assert order is None

@pytest.mark.asyncio
async def test_cancel_order(db_session, mock_rabbitmq):
    """Test order cancellation"""
    # Arrange
    order = Order(
        user_id=str(uuid4()),
        status="PENDING",
        total=Decimal("100.00")
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    
    order_service = OrderService(db_session)
    
    # Act
    cancelled_order = await order_service.cancel_order(str(order.id))
    
    # Assert
    assert cancelled_order.status == "CANCELLED"
    
    # Verify event
    assert any(e["routing_key"] == "order.cancelled" for e in mock_rabbitmq)

@pytest.mark.asyncio
async def test_cannot_cancel_delivered_order(db_session):
    """Test that delivered orders cannot be cancelled"""
    # Arrange
    order = Order(
        user_id=str(uuid4()),
        status="DELIVERED",
        total=Decimal("100.00")
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    
    order_service = OrderService(db_session)
    
    # Act & Assert
    with pytest.raises(ValueError, match="Cannot cancel order"):
        await order_service.cancel_order(str(order.id))
```

### 2.3. Testing Utilities

```python
# services/order/tests/test_utils.py
import pytest
from utils.validators import validate_email, validate_phone
from utils.formatters import format_currency, format_date

def test_validate_email_success():
    """Test valid email"""
    assert validate_email("user@example.com") == True

def test_validate_email_invalid():
    """Test invalid email"""
    assert validate_email("invalid-email") == False
    assert validate_email("@example.com") == False
    assert validate_email("user@") == False

def test_format_currency():
    """Test currency formatting"""
    assert format_currency(1000.50, "USD") == "$1,000.50"
    assert format_currency(999.99, "EUR") == "€999.99"

def test_format_date():
    """Test date formatting"""
    from datetime import datetime
    dt = datetime(2024, 11, 10, 15, 30, 0)
    assert format_date(dt, "%Y-%m-%d") == "2024-11-10"
```

### 2.4. Running Unit Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html --cov-report=term

# Run specific test file
pytest tests/test_order_service.py

# Run specific test
pytest tests/test_order_service.py::test_create_order_success

# Run with verbose output
pytest -v

# Run with print statements
pytest -s

# Run in parallel
pytest -n auto

# Run only failed tests
pytest --lf

# Run with markers
pytest -m "slow"
```

---

## 3. Integration Testing

### 3.1. API Integration Tests

```python
# services/order/tests/integration/test_order_api.py
import pytest
from httpx import AsyncClient
from uuid import uuid4

@pytest.mark.asyncio
async def test_create_order_endpoint(client: AsyncClient, db_session):
    """Test create order API endpoint"""
    # Arrange
    order_data = {
        "items": [
            {
                "product_id": str(uuid4()),
                "quantity": 2,
                "unit_price": 10.00
            }
        ],
        "shipping_address": {
            "street": "123 Main St",
            "city": "Test City",
            "country": "Test Country"
        },
        "payment_method": "CREDIT_CARD"
    }
    
    # Create auth token
    token = create_test_token(user_id=str(uuid4()))
    
    # Act
    response = await client.post(
        "/api/orders",
        json=order_data,
        headers={"Authorization": f"Bearer {token}"}
    )
    
    # Assert
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["status"] == "PENDING"
    assert data["total"] == 20.00

@pytest.mark.asyncio
async def test_get_order_endpoint(client: AsyncClient, db_session):
    """Test get order API endpoint"""
    # Arrange
    user_id = str(uuid4())
    order = await create_test_order(db_session, user_id)
    token = create_test_token(user_id=user_id)
    
    # Act
    response = await client.get(
        f"/api/orders/{order.id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(order.id)

@pytest.mark.asyncio
async def test_unauthorized_access(client: AsyncClient):
    """Test unauthorized API access"""
    # Act
    response = await client.get("/api/orders")
    
    # Assert
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_cannot_access_other_user_order(client: AsyncClient, db_session):
    """Test user cannot access another user's order"""
    # Arrange
    user1_id = str(uuid4())
    user2_id = str(uuid4())
    order = await create_test_order(db_session, user1_id)
    token = create_test_token(user_id=user2_id)  # Different user
    
    # Act
    response = await client.get(
        f"/api/orders/{order.id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    
    # Assert
    assert response.status_code == 403
```

### 3.2. Database Integration Tests

```python
# services/order/tests/integration/test_database.py
import pytest
from models import Order
from sqlalchemy import select

@pytest.mark.asyncio
async def test_database_connection(db_session):
    """Test database connection"""
    result = await db_session.execute(select(1))
    assert result.scalar() == 1

@pytest.mark.asyncio
async def test_order_crud_operations(db_session):
    """Test CRUD operations on Order model"""
    # Create
    order = Order(
        user_id=str(uuid4()),
        status="PENDING",
        total=100.00
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    
    assert order.id is not None
    
    # Read
    stmt = select(Order).where(Order.id == order.id)
    result = await db_session.execute(stmt)
    fetched_order = result.scalar_one()
    assert fetched_order.id == order.id
    
    # Update
    fetched_order.status = "CONFIRMED"
    await db_session.commit()
    await db_session.refresh(fetched_order)
    assert fetched_order.status == "CONFIRMED"
    
    # Delete
    await db_session.delete(fetched_order)
    await db_session.commit()
    
    stmt = select(Order).where(Order.id == order.id)
    result = await db_session.execute(stmt)
    assert result.scalar_one_or_none() is None
```

### 3.3. Cache Integration Tests

```python
# services/order/tests/integration/test_cache.py
import pytest
from cache import redis_client

@pytest.mark.asyncio
async def test_redis_set_get():
    """Test Redis set and get"""
    key = "test:key"
    value = {"data": "test"}
    
    # Set
    await redis_client.set(key, value, ttl=60)
    
    # Get
    result = await redis_client.get(key)
    assert result == value
    
    # Cleanup
    await redis_client.delete(key)

@pytest.mark.asyncio
async def test_redis_expiration():
    """Test Redis key expiration"""
    import asyncio
    
    key = "test:expire"
    value = "test"
    
    # Set with 1 second TTL
    await redis_client.set(key, value, ttl=1)
    
    # Should exist immediately
    assert await redis_client.exists(key)
    
    # Wait for expiration
    await asyncio.sleep(2)
    
    # Should not exist
    assert not await redis_client.exists(key)
```

### 3.4. Message Queue Integration Tests

```python
# services/order/tests/integration/test_messaging.py
import pytest
from messaging.publisher import EventPublisher
from messaging.consumer import EventConsumer
import asyncio

@pytest.mark.asyncio
async def test_publish_and_consume_event():
    """Test publishing and consuming events"""
    # Arrange
    publisher = EventPublisher()
    consumer = EventConsumer(queue_name="test.queue")
    
    received_events = []
    
    def handler(event):
        received_events.append(event)
    
    consumer.register_handler("test.event", handler)
    
    # Setup queue
    consumer.declare_queue(
        queue_name="test.queue",
        exchange="test.exchange",
        routing_keys=["test.event"]
    )
    
    # Act
    event = {"event_type": "test.event", "data": "test"}
    publisher.publish("test.exchange", "test.event", event)
    
    # Consume (with timeout)
    async def consume_with_timeout():
        await asyncio.wait_for(
            consumer.start_consuming(),
            timeout=5.0
        )
    
    try:
        await consume_with_timeout()
    except asyncio.TimeoutError:
        pass
    
    # Assert
    assert len(received_events) > 0
    assert received_events[0]["data"] == "test"
```

---

## 4. End-to-End Testing (E2E)

### 4.1. Playwright Setup

```python
# e2e/conftest.py
import pytest
from playwright.async_api import async_playwright
import asyncio

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for E2E tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def browser():
    """Launch browser for E2E tests"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        yield browser
        await browser.close()

@pytest.fixture
async def page(browser):
    """Create new page for each test"""
    context = await browser.new_context()
    page = await context.new_page()
    yield page
    await context.close()

@pytest.fixture
async def authenticated_page(page):
    """Create authenticated page"""
    # Login
    await page.goto("http://localhost:3000/login")
    await page.fill('input[name="email"]', "test@example.com")
    await page.fill('input[name="password"]', "password123")
    await page.click('button[type="submit"]')
    
    # Wait for redirect
    await page.wait_for_url("http://localhost:3000/dashboard")
    
    yield page
```

### 4.2. E2E Test Examples

```python
# e2e/test_checkout_flow.py
import pytest
from playwright.async_api import Page, expect

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_complete_checkout_flow(authenticated_page: Page):
    """Test complete checkout flow"""
    page = authenticated_page
    
    # 1. Navigate to products
    await page.goto("http://localhost:3000/products")
    await page.wait_for_selector(".product-card")
    
    # 2. Add product to cart
    await page.click(".product-card:first-child .add-to-cart-btn")
    
    # Verify cart count updated
    cart_badge = page.locator(".cart-badge")
    await expect(cart_badge).to_have_text("1")
    
    # 3. Go to cart
    await page.click(".cart-icon")
    await page.wait_for_url("http://localhost:3000/cart")
    
    # Verify product in cart
    await expect(page.locator(".cart-item")).to_have_count(1)
    
    # 4. Proceed to checkout
    await page.click(".checkout-btn")
    await page.wait_for_url("http://localhost:3000/checkout")
    
    # 5. Fill shipping address
    await page.fill('input[name="street"]', "123 Main St")
    await page.fill('input[name="city"]', "Test City")
    await page.fill('input[name="postal_code"]', "12345")
    await page.fill('input[name="country"]', "Test Country")
    
    # 6. Select payment method
    await page.click('input[value="CREDIT_CARD"]')
    
    # 7. Fill credit card info
    await page.fill('input[name="card_number"]', "4242424242424242")
    await page.fill('input[name="exp_month"]', "12")
    await page.fill('input[name="exp_year"]', "2025")
    await page.fill('input[name="cvc"]', "123")
    
    # 8. Place order
    await page.click(".place-order-btn")
    
    # 9. Wait for confirmation
    await page.wait_for_url("http://localhost:3000/order-confirmation")
    
    # 10. Verify order confirmation
    await expect(page.locator(".order-confirmed")).to_be_visible()
    order_number = await page.locator(".order-number").text_content()
    assert order_number is not None

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_search_products(page: Page):
    """Test product search"""
    # Navigate to home
    await page.goto("http://localhost:3000")
    
    # Search for product
    await page.fill('input[name="search"]', "laptop")
    await page.press('input[name="search"]', "Enter")
    
    # Wait for results
    await page.wait_for_selector(".product-card")
    
    # Verify results contain search term
    products = await page.locator(".product-card .product-name").all_text_contents()
    assert any("laptop" in p.lower() for p in products)

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_user_registration(page: Page):
    """Test user registration flow"""
    # Navigate to register page
    await page.goto("http://localhost:3000/register")
    
    # Fill registration form
    await page.fill('input[name="email"]', f"test{int(time.time())}@example.com")
    await page.fill('input[name="username"]', f"testuser{int(time.time())}")
    await page.fill('input[name="password"]', "SecurePass123!")
    await page.fill('input[name="confirm_password"]', "SecurePass123!")
    await page.fill('input[name="first_name"]', "Test")
    await page.fill('input[name="last_name"]', "User")
    
    # Submit form
    await page.click('button[type="submit"]')
    
    # Verify success message
    await expect(page.locator(".success-message")).to_be_visible()

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_add_product_review(authenticated_page: Page):
    """Test adding product review"""
    page = authenticated_page
    
    # Navigate to product page
    await page.goto("http://localhost:3000/products/test-product-id")
    
    # Scroll to review section
    await page.locator(".review-section").scroll_into_view_if_needed()
    
    # Fill review form
    await page.click(".rating-stars .star-5")
    await page.fill('textarea[name="review"]', "Great product! Highly recommended.")
    
    # Submit review
    await page.click(".submit-review-btn")
    
    # Verify review appears
    await expect(page.locator(".review-list .review-item:first-child")).to_contain_text("Great product")
```

### 4.3. Running E2E Tests

```bash
# Install Playwright
pip install playwright
playwright install

# Run E2E tests
pytest e2e/ -m e2e

# Run with headed browser (see what's happening)
pytest e2e/ -m e2e --headed

# Run with slow motion
pytest e2e/ -m e2e --slowmo=1000

# Generate video recordings
pytest e2e/ -m e2e --video=on

# Take screenshots on failure
pytest e2e/ -m e2e --screenshot=only-on-failure
```

---

## 5. Performance Testing

### 5.1. Load Testing with Locust

```python
# load_tests/locustfile.py
from locust import HttpUser, task, between
import random

class EcommerceUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        """Login before starting tasks"""
        response = self.client.post("/api/auth/login", json={
            "email": "test@example.com",
            "password": "password123"
        })
        
        if response.status_code == 200:
            self.token = response.json()["access_token"]
        else:
            self.token = None
    
    @task(3)
    def browse_products(self):
        """Browse products"""
        self.client.get("/api/products")
    
    @task(2)
    def view_product(self):
        """View product details"""
        product_id = random.choice(self.product_ids)
        self.client.get(f"/api/products/{product_id}")
    
    @task(1)
    def add_to_cart(self):
        """Add product to cart"""
        if self.token:
            product_id = random.choice(self.product_ids)
            self.client.post(
                "/api/cart/items",
                json={"product_id": product_id, "quantity": 1},
                headers={"Authorization": f"Bearer {self.token}"}
            )
    
    @task(1)
    def view_cart(self):
        """View cart"""
        if self.token:
            self.client.get(
                "/api/cart",
                headers={"Authorization": f"Bearer {self.token}"}
            )
    
    product_ids = [
        "uuid-1", "uuid-2", "uuid-3", "uuid-4", "uuid-5"
    ]

# Run: locust -f load_tests/locustfile.py --host=http://localhost:8000
```

### 5.2. Performance Test Results

Target metrics:
- **Response Time p95**: < 500ms
- **Response Time p99**: < 1000ms
- **Throughput**: > 1000 req/s
- **Error Rate**: < 0.1%
- **CPU Usage**: < 70%
- **Memory Usage**: < 80%

---

## 6. Test Coverage

### 6.1. Coverage Configuration

```ini
# .coveragerc
[run]
source = .
omit =
    */tests/*
    */venv/*
    */__pycache__/*
    */migrations/*
    setup.py

[report]
exclude_lines =
    pragma: no cover
    def __repr__
    raise AssertionError
    raise NotImplementedError
    if __name__ == .__main__.:
    if TYPE_CHECKING:
    @abstractmethod

precision = 2
```

### 6.2. Coverage Goals

- **Overall Coverage**: > 80%
- **Critical Paths**: > 95% (order, payment, auth)
- **Business Logic**: > 90%
- **API Endpoints**: > 85%
- **Utilities**: > 80%

---

## 7. Continuous Integration

### 7.1. Test Automation in CI/CD

```yaml
# .github/workflows/tests.yml
name: Run Tests

on: [push, pull_request]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pytest tests/unit --cov --cov-report=xml
      - uses: codecov/codecov-action@v3
  
  integration-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: postgres123
      redis:
        image: redis:7-alpine
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
      - run: pip install -r requirements.txt
      - run: pytest tests/integration
  
  e2e-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - run: docker-compose up -d
      - run: pip install playwright
      - run: playwright install
      - run: pytest e2e/ -m e2e
      - run: docker-compose down
```

---

## 8. Testing Best Practices

### 8.1. General Principles

1. ✅ **Test behavior, not implementation**
2. ✅ **One assertion per test** (when possible)
3. ✅ **Use descriptive test names**
4. ✅ **Follow AAA pattern** (Arrange, Act, Assert)
5. ✅ **Keep tests independent** (no order dependency)
6. ✅ **Use fixtures for common setup**
7. ✅ **Mock external dependencies**
8. ✅ **Test edge cases and error conditions**
9. ✅ **Keep tests fast** (unit tests < 10ms, integration < 100ms)
10. ✅ **Maintain high coverage** but don't obsess over 100%

### 8.2. Test Organization

```
services/order/
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Shared fixtures
│   ├── unit/                    # Unit tests
│   │   ├── test_order_service.py
│   │   ├── test_validators.py
│   │   └── test_utils.py
│   ├── integration/             # Integration tests
│   │   ├── test_order_api.py
│   │   ├── test_database.py
│   │   └── test_cache.py
│   └── fixtures/                # Test data
│       ├── orders.json
│       └── users.json
```

### 8.3. Test Data Management

```python
# tests/fixtures/factory.py
from factory import Factory, Faker, SubFactory
from models import Order, User

class UserFactory(Factory):
    class Meta:
        model = User
    
    email = Faker('email')
    username = Faker('user_name')
    first_name = Faker('first_name')
    last_name = Faker('last_name')

class OrderFactory(Factory):
    class Meta:
        model = Order
    
    user = SubFactory(UserFactory)
    status = "PENDING"
    total = Faker('pydecimal', left_digits=4, right_digits=2, positive=True)

# Usage
order = OrderFactory.create()
```

---

## 9. Summary

### Test Types Summary

| Test Type | Tools | Coverage | Speed | Cost |
|-----------|-------|----------|-------|------|
| **Unit** | pytest | 60% | Fast | Low |
| **Integration** | pytest, TestClient | 30% | Medium | Medium |
| **E2E** | Playwright | 10% | Slow | High |
| **Load** | Locust | N/A | Slow | High |

### Testing Commands

```bash
# Run all tests
pytest

# Run specific test types
pytest tests/unit
pytest tests/integration
pytest e2e/ -m e2e

# With coverage
pytest --cov=. --cov-report=html

# Run in parallel
pytest -n auto

# Run with specific markers
pytest -m "slow"
pytest -m "not slow"

# Continuous testing
pytest-watch

# Load testing
locust -f locustfile.py
```

### Test Quality Metrics

- ✅ **Coverage**: > 80%
- ✅ **Test Execution Time**: < 5 minutes
- ✅ **Flaky Tests**: 0%
- ✅ **Test Maintenance**: Low effort
- ✅ **Bug Detection**: High effectiveness

