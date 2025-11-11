# 📡 Communication Patterns - REST, gRPC & RabbitMQ

**3 Phương Thức Giao Tiếp Trong Microservices**

---

## 🎯 OVERVIEW

Hệ thống sử dụng **3 protocols** cho các mục đích khác nhau:

| Protocol | Use Case | Ưu điểm | Nhược điểm |
|----------|----------|---------|------------|
| **REST API** | Frontend ↔ Backend | HTTP standard, dễ debug | Chậm hơn gRPC |
| **gRPC** | Service ↔ Service | Nhanh, type-safe, streaming | Phức tạp hơn REST |
| **RabbitMQ** | Event-driven, async | Decoupled, scalable | Eventual consistency |

---

## 1️⃣ REST API - Client-Facing Communication

### Khi nào dùng:
- ✅ Frontend (Next.js) → API Gateway
- ✅ API Gateway → Services (external requests)
- ✅ Public APIs cho third-party
- ✅ CRUD operations đơn giản

### Ví dụ:
```
Browser → (HTTP/JSON) → Gateway → (HTTP/JSON) → User Service
```

### Implementation:
```python
# services/user/api/routes/users.py
@router.get("/{user_id}", response_model=UserProfileResponse)
async def get_user_profile(user_id: str, db: AsyncSession = Depends(get_db)):
    """REST endpoint for client requests"""
    return await fetch_profile(user_id, db)
```

### Ports:
- Gateway: `3000`
- Auth: `8001`
- User: `8002`
- Product: `8003`
- Order: `8004`
- Cart: `8005`
- Payment: `8006`
- Inventory: `8007`
- Notification: `8008`
- Review: `8009`

---

## 2️⃣ gRPC - Service-to-Service Communication

### Khi nào dùng:
- ✅ Service → Service (internal calls)
- ✅ High-performance requirements
- ✅ Type-safe contracts (Protobuf)
- ✅ Bi-directional streaming
- ✅ Real-time data sync

### Use Cases:

#### A. Order Service → Inventory Service (gRPC)
**Lý do**: Cần check stock nhanh, synchronous response
```
Order Service --(gRPC)--> Inventory Service
    "Reserve 10 units of product X"
    ← "OK, reserved" or "Out of stock"
```

#### B. Order Service → Payment Service (gRPC)
**Lý do**: Payment critical, cần immediate response
```
Order Service --(gRPC)--> Payment Service
    "Process payment $100"
    ← "Payment successful" or "Failed"
```

#### C. User Service → Auth Service (gRPC)
**Lý do**: Token verification nhanh, high frequency
```
User Service --(gRPC)--> Auth Service
    "Verify token xyz"
    ← "Valid" or "Invalid"
```

### Protobuf Definitions:

```protobuf
// common/proto/inventory.proto
syntax = "proto3";

service InventoryService {
  rpc ReserveStock(ReserveRequest) returns (ReserveResponse);
  rpc ReleaseStock(ReleaseRequest) returns (ReleaseResponse);
  rpc CheckStock(CheckStockRequest) returns (CheckStockResponse);
}

message ReserveRequest {
  string order_id = 1;
  repeated StockItem items = 2;
}

message StockItem {
  string product_id = 1;
  int32 quantity = 2;
}

message ReserveResponse {
  bool success = 1;
  string message = 2;
  repeated string reserved_ids = 3;
}
```

### Implementation:

**Server Side (Inventory Service)**:
```python
# services/inventory/grpc_server.py
import grpc
from concurrent import futures
import inventory_pb2
import inventory_pb2_grpc

class InventoryServicer(inventory_pb2_grpc.InventoryServiceServicer):
    async def ReserveStock(self, request, context):
        try:
            # Reserve stock logic
            reserved_ids = await reserve_stock(request.order_id, request.items)
            return inventory_pb2.ReserveResponse(
                success=True,
                message="Stock reserved",
                reserved_ids=reserved_ids
            )
        except OutOfStockError as e:
            return inventory_pb2.ReserveResponse(
                success=False,
                message=str(e)
            )

async def serve():
    server = grpc.aio.server(futures.ThreadPoolExecutor(max_workers=10))
    inventory_pb2_grpc.add_InventoryServiceServicer_to_server(
        InventoryServicer(), server
    )
    server.add_insecure_port('[::]:50051')
    await server.start()
    await server.wait_for_termination()
```

**Client Side (Order Service)**:
```python
# services/order/grpc_clients/inventory_client.py
import grpc
import inventory_pb2
import inventory_pb2_grpc

class InventoryClient:
    def __init__(self, host='localhost', port=50051):
        self.channel = grpc.aio.insecure_channel(f'{host}:{port}')
        self.stub = inventory_pb2_grpc.InventoryServiceStub(self.channel)
    
    async def reserve_stock(self, order_id: str, items: list):
        request = inventory_pb2.ReserveRequest(
            order_id=order_id,
            items=[
                inventory_pb2.StockItem(
                    product_id=item['product_id'],
                    quantity=item['quantity']
                ) for item in items
            ]
        )
        response = await self.stub.ReserveStock(request)
        return response
```

**Usage in Order Service**:
```python
# services/order/api/routes/orders.py
from grpc_clients.inventory_client import InventoryClient

inventory_client = InventoryClient(host='inventory', port=50051)

@router.post("/")
async def create_order(data: OrderCreate, db: AsyncSession = Depends(get_db)):
    # Create order
    order = Order(...)
    db.add(order)
    await db.flush()
    
    # Reserve stock via gRPC
    stock_response = await inventory_client.reserve_stock(
        order_id=str(order.id),
        items=[{'product_id': item.product_id, 'quantity': item.quantity} 
               for item in data.items]
    )
    
    if not stock_response.success:
        await db.rollback()
        raise HTTPException(400, detail="Out of stock")
    
    await db.commit()
    return order
```

### gRPC Ports:
- Auth gRPC: `50001`
- User gRPC: `50002`
- Product gRPC: `50003`
- Order gRPC: `50004`
- Inventory gRPC: `50051`
- Payment gRPC: `50006`

---

## 3️⃣ RabbitMQ - Event-Driven Async Communication

### Khi nào dùng:
- ✅ Fire-and-forget events
- ✅ Background jobs
- ✅ Notifications
- ✅ Saga orchestration
- ✅ Audit logging
- ✅ Data replication

### Architecture:

```
┌─────────────┐        ┌─────────────┐
│Order Service│───────→│  RabbitMQ   │
└─────────────┘  pub   └─────────────┘
                              │
                              │ fanout/topic
                ┌─────────────┼─────────────┬─────────────┐
                ↓             ↓             ↓             ↓
         ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
         │Inventory │  │ Payment  │  │Notifi-   │  │ Analytics│
         │ Service  │  │ Service  │  │cation    │  │ Service  │
         └──────────┘  └──────────┘  └──────────┘  └──────────┘
```

### Use Cases:

#### A. Order Created → Multiple Consumers
**Event**: `order.created`
**Consumers**:
- Inventory Service: Reserve stock
- Payment Service: Process payment
- Notification Service: Send confirmation email
- Analytics Service: Track order

#### B. User Registered → Welcome Flow
**Event**: `user.registered`
**Consumers**:
- Email Service: Send welcome email
- Analytics Service: Track signup
- Recommendation Service: Initialize preferences

#### C. Payment Completed → Saga Continuation
**Event**: `payment.completed`
**Consumers**:
- Order Service: Update order status
- Shipping Service: Prepare shipment
- Notification Service: Notify customer

### Implementation:

**Publisher (Order Service)**:
```python
# services/order/events/publisher.py
from common.messaging.publisher import EventPublisher
from common.events.schemas import OrderCreatedEvent

class OrderEventPublisher:
    def __init__(self):
        self.publisher = EventPublisher(
            host="rabbitmq",
            port=5672,
            username="guest",
            password="guest"
        )
        self.publisher.declare_exchange("order.events", "topic")
    
    async def publish_order_created(self, order):
        event = OrderCreatedEvent(
            order_id=str(order.id),
            user_id=str(order.user_id),
            order_number=order.order_number,
            total=float(order.total),
            items=[
                {
                    "product_id": str(item.product_id),
                    "quantity": item.quantity,
                    "price": float(item.unit_price)
                }
                for item in order.items
            ],
            shipping_address=order.shipping_address,
            payment_method=order.payment_method
        )
        
        self.publisher.publish(
            exchange="order.events",
            routing_key="order.created",
            event=event.dict()
        )
        
        logger.info(f"Published order.created event for order {order.id}")
```

**Consumer (Inventory Service)**:
```python
# services/inventory/events/consumer.py
from common.messaging.consumer import EventConsumer
import json
import logging

logger = logging.getLogger(__name__)

class InventoryEventConsumer:
    def __init__(self):
        self.consumer = EventConsumer(
            host="rabbitmq",
            port=5672,
            username="guest",
            password="guest"
        )
    
    async def start(self):
        """Start consuming events"""
        # Declare exchange and queue
        self.consumer.channel.exchange_declare(
            exchange="order.events",
            exchange_type="topic",
            durable=True
        )
        
        queue_name = "inventory.order_events"
        self.consumer.channel.queue_declare(queue=queue_name, durable=True)
        self.consumer.channel.queue_bind(
            exchange="order.events",
            queue=queue_name,
            routing_key="order.created"
        )
        
        # Start consuming
        self.consumer.channel.basic_consume(
            queue=queue_name,
            on_message_callback=self.handle_order_created,
            auto_ack=False
        )
        
        logger.info(f"Started consuming from {queue_name}")
        self.consumer.channel.start_consuming()
    
    def handle_order_created(self, ch, method, properties, body):
        """Handle order.created event"""
        try:
            event = json.loads(body)
            logger.info(f"Received order.created: {event['order_id']}")
            
            # Reserve stock
            for item in event['items']:
                self.reserve_stock(item['product_id'], item['quantity'])
            
            # Acknowledge message
            ch.basic_ack(delivery_tag=method.delivery_tag)
            logger.info(f"Processed order.created for {event['order_id']}")
            
        except Exception as e:
            logger.error(f"Failed to process order.created: {e}")
            # Reject and requeue
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
```

**Start Consumer in Main**:
```python
# services/inventory/main.py
from fastapi import FastAPI
from events.consumer import InventoryEventConsumer
import asyncio

app = FastAPI()

consumer = InventoryEventConsumer()

@app.on_event("startup")
async def start_consumer():
    """Start RabbitMQ consumer in background"""
    asyncio.create_task(asyncio.to_thread(consumer.start))
    logger.info("RabbitMQ consumer started")

@app.on_event("shutdown")
async def stop_consumer():
    """Stop consumer gracefully"""
    # Cleanup
    pass
```

### RabbitMQ Exchanges & Routing Keys:

```yaml
Exchanges:
  - order.events (topic)
  - user.events (topic)
  - payment.events (topic)
  - inventory.events (topic)

Routing Keys:
  order.events:
    - order.created
    - order.confirmed
    - order.shipped
    - order.completed
    - order.cancelled
  
  user.events:
    - user.registered
    - user.verified
    - user.updated
  
  payment.events:
    - payment.initiated
    - payment.completed
    - payment.failed
    - payment.refunded
  
  inventory.events:
    - stock.reserved
    - stock.released
    - stock.depleted
```

---

## 🎨 DECISION MATRIX

### Chọn Protocol Nào?

| Scenario | Protocol | Lý do |
|----------|----------|-------|
| Frontend lấy danh sách sản phẩm | **REST** | HTTP standard, cacheable |
| Order Service check stock | **gRPC** | Fast, synchronous, critical |
| Order Service process payment | **gRPC** | Immediate response needed |
| Gửi email xác nhận đơn hàng | **RabbitMQ** | Async, không cần response ngay |
| Update analytics khi order created | **RabbitMQ** | Fire-and-forget, không ảnh hưởng main flow |
| Service-to-service token verify | **gRPC** | High frequency, low latency |
| Saga orchestration (order flow) | **RabbitMQ** | Event choreography, decoupled |
| Real-time product search | **gRPC streaming** | Bi-directional, real-time |
| Public API cho partners | **REST** | Standard, easy to integrate |

---

## 📊 ARCHITECTURE DIAGRAM

```
┌──────────────────────────────────────────────────────────────────┐
│                         FRONTEND (Next.js)                        │
└───────────────────────────┬──────────────────────────────────────┘
                            │ REST (HTTP/JSON)
                            ↓
┌──────────────────────────────────────────────────────────────────┐
│                       API GATEWAY (FastAPI)                       │
│                         Port: 3000                                │
└─────┬────────────────────┬─────────────────────────────┬─────────┘
      │ REST               │ REST                        │ REST
      ↓                    ↓                             ↓
┌──────────┐         ┌──────────┐                 ┌──────────┐
│   Auth   │         │   User   │                 │ Product  │
│ Service  │         │ Service  │                 │ Service  │
│ :8001    │         │ :8002    │                 │ :8003    │
└────┬─────┘         └────┬─────┘                 └────┬─────┘
     │ gRPC               │ gRPC                       │
     │ :50001             │ :50002                     │
     └────────────────────┴────────────────────────────┘
                          │
     ┌────────────────────┴────────────────────────────┐
     │                                                  │
     ↓ gRPC                                            ↓ gRPC
┌──────────┐    gRPC      ┌──────────┐         ┌──────────┐
│  Order   │──────────────→ Inventory│         │ Payment  │
│ Service  │    :50051    │ Service  │         │ Service  │
│ :8004    │              │ :8007    │         │ :8006    │
└────┬─────┘              └────┬─────┘         └────┬─────┘
     │                         │                     │
     │ RabbitMQ                │ RabbitMQ           │ RabbitMQ
     │ publish                 │ consume            │ consume
     └─────────────────────────┼────────────────────┘
                               ↓
                    ┌──────────────────┐
                    │    RabbitMQ      │
                    │  Message Broker  │
                    │   :5672, :15672  │
                    └──────────────────┘
                               │
                               │ fanout to consumers
                ┌──────────────┼──────────────┐
                ↓              ↓              ↓
         ┌──────────┐   ┌──────────┐  ┌──────────┐
         │Notifi-   │   │Analytics │  │ Audit    │
         │cation    │   │ Service  │  │ Service  │
         └──────────┘   └──────────┘  └──────────┘
```

---

## 🚀 IMPLEMENTATION PLAN

### Phase 1: gRPC for Critical Services (Priority: HIGH)
**Services**: Order ↔ Inventory, Order ↔ Payment

1. Define `.proto` files
2. Generate Python code
3. Implement gRPC servers
4. Create gRPC clients
5. Update Order Service to use gRPC

### Phase 2: RabbitMQ for Event-Driven (Priority: HIGH)
**Events**: order.created, user.registered, payment.completed

1. Update publishers in services
2. Create consumer workers
3. Start consumers as background tasks
4. Test event flow end-to-end

### Phase 3: gRPC for Auth & User (Priority: MEDIUM)
**Services**: Token verification, profile lookup

1. Add gRPC to Auth Service
2. Add gRPC to User Service
3. Update Gateway to use gRPC for auth

### Phase 4: Monitoring & Observability (Priority: MEDIUM)
1. gRPC metrics to Prometheus
2. RabbitMQ queue monitoring
3. Distributed tracing across protocols

---

## 📝 FILES TO CREATE

```
common/
├── proto/                    # NEW
│   ├── auth.proto
│   ├── inventory.proto
│   ├── payment.proto
│   └── user.proto
├── proto_gen/               # NEW (generated)
│   ├── auth_pb2.py
│   ├── auth_pb2_grpc.py
│   └── ...
└── messaging/
    ├── publisher.py         # EXISTS (enhance)
    └── consumer.py          # EXISTS (enhance)

services/order/
├── grpc_clients/            # NEW
│   ├── inventory_client.py
│   └── payment_client.py
├── events/                  # NEW
│   └── publisher.py
└── main.py                  # UPDATE (add gRPC clients)

services/inventory/
├── grpc_server.py           # NEW
├── events/                  # NEW
│   └── consumer.py
└── main.py                  # UPDATE (start gRPC + consumer)

services/payment/
├── grpc_server.py           # NEW
├── events/                  # NEW
│   └── consumer.py
└── main.py                  # UPDATE

docker-compose.yml           # UPDATE (add gRPC ports)
```

---

## 🎓 LEARNING OUTCOMES

Sau khi implement, bạn sẽ hiểu:

1. **REST API**: Standard, dễ dùng, tốt cho client-facing
2. **gRPC**: Nhanh, type-safe, tốt cho service-to-service
3. **RabbitMQ**: Async, decoupled, tốt cho event-driven

**Khi nào dùng cái gì**: Đã có decision matrix rõ ràng!

---

Sẵn sàng implement chưa? 🚀

