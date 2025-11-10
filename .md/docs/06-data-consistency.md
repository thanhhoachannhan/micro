# Transaction & Data Consistency

## 1. Thách Thức Trong Microservices

Trong kiến trúc microservices với **Database per Service**, việc maintain data consistency là thách thức lớn:

### Problems:
- ❌ Không thể dùng ACID transactions across services
- ❌ Distributed transactions (2PC) quá phức tạp và slow
- ❌ Network failures có thể dẫn đến inconsistent state
- ❌ Eventual consistency khó debug

### Solutions:
- ✅ **Saga Pattern** - Orchestrate distributed transactions
- ✅ **Outbox Pattern** - Reliable event publishing
- ✅ **Event Sourcing** - Audit trail của tất cả changes
- ✅ **CQRS** - Separate read/write models

---

## 2. Saga Pattern

### 2.1. Saga là gì?

**Saga** là một sequence of local transactions. Mỗi transaction update database và publish event. Nếu một transaction fail, saga thực hiện **compensating transactions** để rollback.

### 2.2. Hai Loại Saga

**1. Choreography Saga** (Event-driven)
```
Order Service → publishes "order.created"
    ↓
Inventory Service → consumes, reserves stock → publishes "inventory.reserved"
    ↓
Payment Service → consumes, processes payment → publishes "payment.completed"
    ↓
Order Service → consumes, marks order as confirmed
```

**Pros**: Loose coupling, no central orchestrator
**Cons**: Hard to track, complex error handling

**2. Orchestration Saga** (Centralized)
```
Order Service (Orchestrator)
    ↓
    ├── Call Inventory Service (reserve)
    ├── Call Payment Service (charge)
    ├── Call Notification Service (notify)
    └── Update order status
```

**Pros**: Easy to track, centralized logic, easier error handling
**Cons**: Orchestrator can become bottleneck

**Recommendation**: Dùng **Orchestration Saga** cho hệ thống này (easier to maintain)

---

## 3. Order Saga Implementation

### 3.1. Saga State Machine

```
Order Saga States:
┌─────────────────────────────────────────────────────────┐
│                                                         │
│  STARTED                                                │
│    ↓                                                    │
│  INVENTORY_PENDING                                      │
│    ↓                                                    │
│  INVENTORY_RESERVED                                     │
│    ↓                                                    │
│  PAYMENT_PENDING                                        │
│    ↓                                                    │
│  PAYMENT_COMPLETED                                      │
│    ↓                                                    │
│  NOTIFICATION_SENT                                      │
│    ↓                                                    │
│  COMPLETED                                              │
│                                                         │
│  [At any step, if failure → COMPENSATING → FAILED]     │
└─────────────────────────────────────────────────────────┘
```

### 3.2. Saga Orchestrator

```python
# services/order/saga/order_saga.py
from enum import Enum
from typing import Dict, Any, List
import logging
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)

class SagaState(Enum):
    STARTED = "STARTED"
    INVENTORY_PENDING = "INVENTORY_PENDING"
    INVENTORY_RESERVED = "INVENTORY_RESERVED"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAYMENT_COMPLETED = "PAYMENT_COMPLETED"
    NOTIFICATION_SENT = "NOTIFICATION_SENT"
    COMPLETED = "COMPLETED"
    COMPENSATING = "COMPENSATING"
    FAILED = "FAILED"

@dataclass
class SagaStep:
    name: str
    action: callable
    compensation: callable
    retry_count: int = 0
    max_retries: int = 3

class OrderSaga:
    """
    Orchestrator for order creation saga
    """
    
    def __init__(
        self,
        order_id: str,
        order_data: Dict[str, Any],
        inventory_client,
        payment_client,
        notification_client,
        db
    ):
        self.order_id = order_id
        self.order_data = order_data
        self.inventory_client = inventory_client
        self.payment_client = payment_client
        self.notification_client = notification_client
        self.db = db
        
        self.state = SagaState.STARTED
        self.completed_steps: List[str] = []
        self.compensation_needed = False
        
        # Define saga steps
        self.steps = [
            SagaStep(
                name="reserve_inventory",
                action=self._reserve_inventory,
                compensation=self._release_inventory
            ),
            SagaStep(
                name="process_payment",
                action=self._process_payment,
                compensation=self._refund_payment
            ),
            SagaStep(
                name="send_notification",
                action=self._send_notification,
                compensation=None  # Notification doesn't need compensation
            )
        ]
    
    async def execute(self) -> bool:
        """
        Execute saga steps sequentially
        """
        try:
            # Save initial saga state
            await self._save_saga_state()
            
            # Execute each step
            for step in self.steps:
                logger.info(f"Executing saga step: {step.name} for order {self.order_id}")
                
                # Update state
                await self._update_state(f"{step.name.upper()}_PENDING")
                
                # Execute step with retry
                success = await self._execute_step_with_retry(step)
                
                if not success:
                    logger.error(f"Saga step {step.name} failed for order {self.order_id}")
                    await self._compensate()
                    return False
                
                # Mark step as completed
                self.completed_steps.append(step.name)
                await self._save_saga_state()
            
            # All steps completed
            self.state = SagaState.COMPLETED
            await self._save_saga_state()
            
            # Update order status
            await self.db.update_order_status(self.order_id, "CONFIRMED")
            
            logger.info(f"Saga completed successfully for order {self.order_id}")
            return True
        
        except Exception as e:
            logger.error(f"Saga execution error: {e}")
            await self._compensate()
            return False
    
    async def _execute_step_with_retry(self, step: SagaStep) -> bool:
        """
        Execute step with retry logic
        """
        for attempt in range(step.max_retries):
            try:
                await step.action()
                return True
            except Exception as e:
                logger.warning(f"Step {step.name} attempt {attempt + 1} failed: {e}")
                step.retry_count = attempt + 1
                
                if attempt < step.max_retries - 1:
                    # Wait before retry (exponential backoff)
                    import asyncio
                    await asyncio.sleep(2 ** attempt)
                else:
                    logger.error(f"Step {step.name} failed after {step.max_retries} attempts")
                    return False
        
        return False
    
    async def _compensate(self):
        """
        Execute compensation transactions for completed steps
        """
        logger.info(f"Starting compensation for order {self.order_id}")
        self.state = SagaState.COMPENSATING
        await self._save_saga_state()
        
        # Execute compensations in reverse order
        for step_name in reversed(self.completed_steps):
            step = next(s for s in self.steps if s.name == step_name)
            
            if step.compensation:
                try:
                    logger.info(f"Compensating step: {step.name}")
                    await step.compensation()
                except Exception as e:
                    logger.error(f"Compensation failed for step {step.name}: {e}")
                    # Log to dead letter queue for manual intervention
                    await self._log_compensation_failure(step.name, str(e))
        
        # Mark saga as failed
        self.state = SagaState.FAILED
        await self._save_saga_state()
        
        # Update order status
        await self.db.update_order_status(self.order_id, "FAILED")
    
    # ==================== Saga Steps ====================
    
    async def _reserve_inventory(self):
        """
        Step 1: Reserve inventory via gRPC
        """
        items = self.order_data["items"]
        
        # Call Inventory Service
        reservation_id = self.inventory_client.reserve_stock(
            self.order_id,
            items
        )
        
        # Save reservation ID
        await self.db.update_order_metadata(
            self.order_id,
            {"reservation_id": reservation_id}
        )
        
        self.state = SagaState.INVENTORY_RESERVED
        logger.info(f"Inventory reserved: {reservation_id}")
    
    async def _release_inventory(self):
        """
        Compensation 1: Release inventory reservation
        """
        self.inventory_client.release_stock(self.order_id)
        logger.info(f"Inventory released for order {self.order_id}")
    
    async def _process_payment(self):
        """
        Step 2: Process payment via gRPC
        """
        payment_data = {
            "order_id": self.order_id,
            "amount": self.order_data["total"],
            "currency": self.order_data.get("currency", "USD"),
            "payment_method": self.order_data["payment_method"]
        }
        
        # Call Payment Service
        payment_id = self.payment_client.process_payment(payment_data)
        
        # Save payment ID
        await self.db.update_order_metadata(
            self.order_id,
            {"payment_id": payment_id}
        )
        
        self.state = SagaState.PAYMENT_COMPLETED
        logger.info(f"Payment processed: {payment_id}")
    
    async def _refund_payment(self):
        """
        Compensation 2: Refund payment
        """
        order_metadata = await self.db.get_order_metadata(self.order_id)
        payment_id = order_metadata.get("payment_id")
        
        if payment_id:
            self.payment_client.refund_payment(payment_id)
            logger.info(f"Payment refunded: {payment_id}")
    
    async def _send_notification(self):
        """
        Step 3: Send order confirmation notification
        """
        notification_data = {
            "type": "order_confirmation",
            "user_id": self.order_data["user_id"],
            "order_id": self.order_id,
            "email": self.order_data["user_email"]
        }
        
        # Call Notification Service (async via event)
        self.notification_client.send_notification(notification_data)
        
        self.state = SagaState.NOTIFICATION_SENT
        logger.info(f"Notification sent for order {self.order_id}")
    
    # ==================== State Management ====================
    
    async def _save_saga_state(self):
        """
        Save saga state to database
        """
        await self.db.save_saga_state(
            order_id=self.order_id,
            saga_status=self.state.value,
            steps_completed=self.completed_steps,
            compensation_needed=self.compensation_needed,
            updated_at=datetime.utcnow()
        )
    
    async def _update_state(self, state_name: str):
        """
        Update saga state
        """
        self.state = SagaState[state_name]
        await self._save_saga_state()
    
    async def _log_compensation_failure(self, step_name: str, error: str):
        """
        Log compensation failure for manual intervention
        """
        await self.db.log_saga_error(
            order_id=self.order_id,
            step_name=step_name,
            error_message=error,
            requires_manual_intervention=True
        )

# ==================== Usage ====================

async def create_order_with_saga(order_data: dict, user_id: str):
    """
    Create order using saga pattern
    """
    # 1. Create order in database (status: PENDING)
    order = await db.create_order(
        user_id=user_id,
        items=order_data["items"],
        total=order_data["total"],
        shipping_address=order_data["shipping_address"],
        payment_method=order_data["payment_method"],
        status="PENDING"
    )
    
    # 2. Create and execute saga
    saga = OrderSaga(
        order_id=str(order.id),
        order_data={**order_data, "user_id": user_id},
        inventory_client=inventory_client,
        payment_client=payment_client,
        notification_client=notification_client,
        db=db
    )
    
    success = await saga.execute()
    
    if success:
        return {"order_id": str(order.id), "status": "CONFIRMED"}
    else:
        return {"order_id": str(order.id), "status": "FAILED"}
```

---

## 4. Outbox Pattern

### 4.1. Problem

Khi service cần update database VÀ publish event:
```python
# Risky approach
await db.create_order(order)
publisher.publish("order.created", event)  # What if this fails?
```

**Problems**:
- Nếu publish fails → database updated nhưng event không được gửi
- Inconsistent state giữa database và message broker

### 4.2. Solution: Outbox Pattern

**Idea**: Store events in database as part of the same transaction, then publish later.

```sql
-- Outbox Table
CREATE TABLE outbox_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    aggregate_id UUID NOT NULL,  -- Order ID, User ID, etc.
    aggregate_type VARCHAR(50) NOT NULL,  -- 'order', 'payment', etc.
    event_type VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    published_at TIMESTAMP,
    published BOOLEAN DEFAULT false,
    retry_count INTEGER DEFAULT 0
);

CREATE INDEX idx_outbox_published ON outbox_events(published) WHERE published = false;
CREATE INDEX idx_outbox_created ON outbox_events(created_at);
```

### 4.3. Implementation

```python
# common/outbox/outbox_publisher.py
import asyncio
import logging
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class OutboxPublisher:
    """
    Publish events from outbox table to message broker
    """
    
    def __init__(self, db, message_publisher, poll_interval: int = 5):
        self.db = db
        self.message_publisher = message_publisher
        self.poll_interval = poll_interval
        self.running = False
    
    async def start(self):
        """
        Start polling outbox table
        """
        self.running = True
        logger.info("Outbox publisher started")
        
        while self.running:
            try:
                await self._process_outbox_events()
            except Exception as e:
                logger.error(f"Error processing outbox: {e}")
            
            await asyncio.sleep(self.poll_interval)
    
    def stop(self):
        """
        Stop polling
        """
        self.running = False
        logger.info("Outbox publisher stopped")
    
    async def _process_outbox_events(self):
        """
        Fetch unpublished events and publish them
        """
        # Get unpublished events (with limit)
        events = await self.db.get_unpublished_outbox_events(limit=100)
        
        if not events:
            return
        
        logger.info(f"Processing {len(events)} outbox events")
        
        for event in events:
            try:
                # Publish event to RabbitMQ
                self.message_publisher.publish(
                    exchange=self._get_exchange(event.aggregate_type),
                    routing_key=event.event_type,
                    event=event.payload
                )
                
                # Mark as published
                await self.db.mark_outbox_event_published(event.id)
                
                logger.debug(f"Published event {event.id}: {event.event_type}")
            
            except Exception as e:
                logger.error(f"Failed to publish event {event.id}: {e}")
                
                # Increment retry count
                await self.db.increment_outbox_retry(event.id)
                
                # If too many retries, move to DLQ
                if event.retry_count >= 5:
                    await self.db.move_outbox_to_dlq(event.id)
    
    def _get_exchange(self, aggregate_type: str) -> str:
        """
        Map aggregate type to exchange name
        """
        exchange_map = {
            "order": "order.events",
            "payment": "payment.events",
            "inventory": "inventory.events",
            "user": "user.events"
        }
        return exchange_map.get(aggregate_type, "default.events")

# ==================== Usage in Service ====================

async def create_order_with_outbox(order_data: dict, user_id: str):
    """
    Create order and save event to outbox (transactional)
    """
    async with db.transaction():
        # 1. Create order
        order = await db.create_order(
            user_id=user_id,
            items=order_data["items"],
            total=order_data["total"],
            status="PENDING"
        )
        
        # 2. Save event to outbox (same transaction)
        event = OrderCreatedEvent(
            order_id=str(order.id),
            user_id=str(user_id),
            total=float(order.total),
            items=[item.dict() for item in order.items]
        )
        
        await db.save_to_outbox(
            aggregate_id=str(order.id),
            aggregate_type="order",
            event_type="order.created",
            payload=event.dict()
        )
        
        # Transaction commits → both order and outbox event saved atomically
    
    return order

# Start outbox publisher in background
outbox_publisher = OutboxPublisher(db, message_publisher)

@app.on_event("startup")
async def startup():
    asyncio.create_task(outbox_publisher.start())

@app.on_event("shutdown")
async def shutdown():
    outbox_publisher.stop()
```

### 4.4. Cleanup Old Events

```python
# Periodic cleanup task
async def cleanup_old_outbox_events():
    """
    Delete old published events (older than 7 days)
    """
    while True:
        try:
            deleted_count = await db.delete_old_outbox_events(days=7)
            logger.info(f"Cleaned up {deleted_count} old outbox events")
        except Exception as e:
            logger.error(f"Error cleaning outbox: {e}")
        
        await asyncio.sleep(86400)  # Run daily
```

---

## 5. Idempotency

### 5.1. Problem

Event có thể được processed nhiều lần (network retry, consumer restart, etc.)

**Example**:
- Event "payment.completed" được sent 2 lần
- Order Service processes it twice → order confirmed twice (wrong!)

### 5.2. Solution: Idempotency Keys

```python
# Idempotency table
CREATE TABLE idempotency_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_key VARCHAR(255) UNIQUE NOT NULL,
    resource_id UUID,
    resource_type VARCHAR(50),
    response JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_idempotency_key ON idempotency_keys(idempotency_key);
```

```python
# common/idempotency/middleware.py
from fastapi import Request, Response, HTTPException
import hashlib
import json

async def idempotency_middleware(request: Request, call_next):
    """
    Ensure idempotent request processing
    """
    # Only apply to POST/PUT/PATCH
    if request.method not in ["POST", "PUT", "PATCH"]:
        return await call_next(request)
    
    # Get idempotency key from header
    idempotency_key = request.headers.get("Idempotency-Key")
    
    if not idempotency_key:
        # Generate from request content
        body = await request.body()
        idempotency_key = hashlib.sha256(
            f"{request.url.path}:{body.decode()}".encode()
        ).hexdigest()
    
    # Check if already processed
    existing = await db.get_by_idempotency_key(idempotency_key)
    
    if existing:
        # Return cached response
        return Response(
            content=json.dumps(existing.response),
            media_type="application/json",
            status_code=200,
            headers={"X-Idempotent-Replay": "true"}
        )
    
    # Process request
    response = await call_next(request)
    
    # Save idempotency key
    if response.status_code in [200, 201]:
        response_body = b""
        async for chunk in response.body_iterator:
            response_body += chunk
        
        await db.save_idempotency_key(
            idempotency_key=idempotency_key,
            response=json.loads(response_body)
        )
        
        return Response(
            content=response_body,
            media_type=response.media_type,
            status_code=response.status_code
        )
    
    return response

# Apply middleware
app.middleware("http")(idempotency_middleware)
```

### 5.3. Event Idempotency

```python
# Event consumer with idempotency
class IdempotentEventConsumer:
    async def process_event(self, event: Dict):
        event_id = event.get("event_id")
        
        # Check if already processed
        if await self.is_event_processed(event_id):
            logger.info(f"Event {event_id} already processed, skipping")
            return
        
        # Process event
        await self._handle_event(event)
        
        # Mark as processed
        await self.mark_event_processed(event_id)
    
    async def is_event_processed(self, event_id: str) -> bool:
        # Check in database or Redis
        return await redis.exists(f"processed_event:{event_id}")
    
    async def mark_event_processed(self, event_id: str):
        # Store in Redis with expiry
        await redis.setex(
            f"processed_event:{event_id}",
            86400 * 7,  # 7 days
            "1"
        )
```

---

## 6. Event Sourcing (Optional)

### 6.1. Concept

Thay vì store current state, store sequence of events that led to that state.

**Example**:
```
Traditional:
orders table: {id: 1, status: "DELIVERED", total: 100}

Event Sourcing:
order_events table:
- OrderCreated {total: 100}
- PaymentCompleted {amount: 100}
- OrderShipped {tracking: "123"}
- OrderDelivered {delivered_at: "2024-01-01"}

→ Current state = replay all events
```

### 6.2. Benefits
- ✅ Complete audit trail
- ✅ Can rebuild state from events
- ✅ Time-travel queries (state at any point)
- ✅ Event replay for debugging

### 6.3. Implementation (Simplified)

```sql
CREATE TABLE order_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    event_data JSONB NOT NULL,
    version INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by UUID
);

CREATE INDEX idx_order_events_order ON order_events(order_id, version);
```

```python
class OrderEventStore:
    """
    Event Store for orders
    """
    
    async def append_event(
        self,
        order_id: str,
        event_type: str,
        event_data: dict,
        expected_version: int = None
    ):
        """
        Append event to event stream
        """
        # Get current version
        current_version = await self.get_current_version(order_id)
        
        # Optimistic concurrency check
        if expected_version is not None and current_version != expected_version:
            raise Exception("Concurrency conflict")
        
        # Append event
        await db.create_order_event(
            order_id=order_id,
            event_type=event_type,
            event_data=event_data,
            version=current_version + 1
        )
    
    async def get_events(self, order_id: str):
        """
        Get all events for an order
        """
        return await db.get_order_events(order_id, order_by="version ASC")
    
    async def rebuild_state(self, order_id: str):
        """
        Rebuild order state from events
        """
        events = await self.get_events(order_id)
        
        # Initial state
        state = {"status": "UNKNOWN"}
        
        # Replay events
        for event in events:
            state = self._apply_event(state, event)
        
        return state
    
    def _apply_event(self, state: dict, event: dict):
        """
        Apply event to state
        """
        event_type = event["event_type"]
        event_data = event["event_data"]
        
        if event_type == "OrderCreated":
            state.update({
                "status": "PENDING",
                "total": event_data["total"],
                "items": event_data["items"]
            })
        elif event_type == "PaymentCompleted":
            state["status"] = "CONFIRMED"
            state["payment_id"] = event_data["payment_id"]
        elif event_type == "OrderShipped":
            state["status"] = "SHIPPED"
            state["tracking_number"] = event_data["tracking_number"]
        elif event_type == "OrderDelivered":
            state["status"] = "DELIVERED"
            state["delivered_at"] = event_data["delivered_at"]
        elif event_type == "OrderCancelled":
            state["status"] = "CANCELLED"
            state["cancellation_reason"] = event_data["reason"]
        
        return state
```

---

## 7. CQRS (Command Query Responsibility Segregation)

### 7.1. Concept

Tách **Command** (write) và **Query** (read) models.

**Benefits**:
- Optimize read queries (denormalized, cached)
- Scale read/write independently
- Different databases for read/write

### 7.2. Implementation

```python
# Command Model (Write)
class OrderCommandService:
    """
    Handle write operations
    """
    
    async def create_order(self, order_data: dict) -> str:
        """
        Create order (write to PostgreSQL)
        """
        order = await db.create_order(order_data)
        
        # Publish event
        event = OrderCreatedEvent(...)
        publisher.publish("order.events", "order.created", event)
        
        return str(order.id)
    
    async def update_order_status(self, order_id: str, status: str):
        """
        Update order status
        """
        await db.update_order_status(order_id, status)
        
        # Publish event
        event = OrderStatusChangedEvent(order_id=order_id, status=status)
        publisher.publish("order.events", "order.status.changed", event)

# Query Model (Read)
class OrderQueryService:
    """
    Handle read operations (from denormalized/cached data)
    """
    
    async def get_order(self, order_id: str):
        """
        Get order (read from Redis cache or read replica)
        """
        # Try cache first
        cached = await redis.get(f"order:{order_id}")
        if cached:
            return json.loads(cached)
        
        # Query from database
        order = await db.get_order(order_id)
        
        # Cache result
        await redis.setex(f"order:{order_id}", 300, json.dumps(order))
        
        return order
    
    async def get_user_orders(self, user_id: str):
        """
        Get user's orders (from denormalized view)
        """
        # Read from materialized view or read replica
        return await db.query("SELECT * FROM user_orders_view WHERE user_id = $1", user_id)

# Event handler to update read model
@event_consumer.register("order.status.changed")
async def update_order_read_model(event: dict):
    """
    Update read model when order status changes
    """
    order_id = event["order_id"]
    
    # Invalidate cache
    await redis.delete(f"order:{order_id}")
    
    # Update denormalized view
    await db.execute(
        "UPDATE user_orders_view SET status = $1 WHERE order_id = $2",
        event["status"],
        order_id
    )
```

---

## 8. Summary

### Patterns Used

| Pattern | Use Case | Benefits | Trade-offs |
|---------|----------|----------|------------|
| **Saga (Orchestration)** | Order processing | Easy to track, centralized logic | Orchestrator can be bottleneck |
| **Outbox** | Reliable event publishing | Guaranteed consistency | Requires polling/CDC |
| **Idempotency** | Prevent duplicate processing | Safe retries | Need to store keys |
| **Event Sourcing** | Audit trail, time-travel | Complete history | Complex queries |
| **CQRS** | Optimize reads | Better performance | Eventual consistency |

### Data Consistency Levels

| Level | Description | Use Case |
|-------|-------------|----------|
| **Strong Consistency** | Immediate consistency | Within single service |
| **Eventual Consistency** | Consistency after some time | Across services (via events) |
| **Causal Consistency** | Order of operations matters | Saga orchestration |

### Best Practices

1. ✅ Use **Saga Pattern** cho distributed transactions
2. ✅ Implement **Outbox Pattern** cho reliable event publishing
3. ✅ Always handle **idempotency** in event consumers
4. ✅ Use **compensating transactions** cho rollbacks
5. ✅ Store **saga state** in database
6. ✅ Implement **retry with exponential backoff**
7. ✅ Have **dead letter queues** for failed messages
8. ✅ Monitor saga execution với distributed tracing
9. ✅ Design events to be **backward compatible**
10. ✅ Keep events **small and focused**

### Error Handling Strategy

```python
# 1. Retry transient errors
# 2. Compensate for business errors
# 3. Log unrecoverable errors (DLQ)
# 4. Alert on compensation failures
# 5. Provide manual intervention tools
```

