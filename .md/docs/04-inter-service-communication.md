# Giao Tiếp Giữa Microservices

## 1. Tổng Quan

Hệ thống sử dụng 3 pattern giao tiếp chính:

| Pattern | Technology | Use Case | Latency | Reliability |
|---------|-----------|----------|---------|-------------|
| **Synchronous REST** | HTTP/JSON | External API (client-facing) | Medium | Moderate |
| **Synchronous gRPC** | Protocol Buffers | Internal service-to-service | Low | High |
| **Asynchronous Events** | RabbitMQ | Background tasks, notifications | N/A | Very High |

---

## 2. REST API (External Communication)

### 2.1. API Gateway Pattern

**Mục đích**: Single entry point cho tất cả client requests

**Implementation**:
```python
# gateway/main.py
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
import httpx
from typing import Dict
import jwt
from datetime import datetime

app = FastAPI(title="API Gateway")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Config từ env
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Compression
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Service Registry
SERVICE_REGISTRY: Dict[str, str] = {
    "auth": "http://auth-service:8001",
    "user": "http://user-service:8002",
    "product": "http://product-service:8003",
    "order": "http://order-service:8004",
    "cart": "http://cart-service:8005",
    "payment": "http://payment-service:8006",
    "inventory": "http://inventory-service:8007",
    "notification": "http://notification-service:8008",
    "review": "http://review-service:8009",
    "search": "http://search-service:8010",
}

# JWT Validation Middleware
async def verify_token(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    
    token = auth_header.split(" ")[1]
    try:
        payload = jwt.decode(
            token, 
            SECRET_KEY,  # From env
            algorithms=["HS256"]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Route Handler with Service Discovery
@app.api_route("/{service}/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy_request(
    service: str,
    path: str,
    request: Request,
    user: dict = Depends(verify_token)
):
    # Check if service exists
    if service not in SERVICE_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Service '{service}' not found")
    
    # Build target URL
    target_url = f"{SERVICE_REGISTRY[service]}/{path}"
    
    # Get query params
    query_params = dict(request.query_params)
    
    # Get request body
    body = None
    if request.method in ["POST", "PUT", "PATCH"]:
        body = await request.body()
    
    # Forward headers (exclude host)
    headers = dict(request.headers)
    headers.pop("host", None)
    
    # Add user context to headers
    if user:
        headers["X-User-ID"] = str(user.get("user_id"))
        headers["X-User-Roles"] = ",".join(user.get("roles", []))
    
    # Make request to service
    async with httpx.AsyncClient() as client:
        try:
            response = await client.request(
                method=request.method,
                url=target_url,
                params=query_params,
                content=body,
                headers=headers,
                timeout=30.0
            )
            
            return response.json() if response.headers.get("content-type") == "application/json" else response.text
            
        except httpx.TimeoutException:
            raise HTTPException(status_code=504, detail="Gateway timeout")
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Service unavailable: {str(e)}")

# Health check
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

# Service health aggregation
@app.get("/health/services")
async def services_health():
    results = {}
    async with httpx.AsyncClient() as client:
        for service_name, service_url in SERVICE_REGISTRY.items():
            try:
                response = await client.get(f"{service_url}/health", timeout=5.0)
                results[service_name] = {
                    "status": "up" if response.status_code == 200 else "down",
                    "response_time": response.elapsed.total_seconds()
                }
            except Exception as e:
                results[service_name] = {"status": "down", "error": str(e)}
    
    return results
```

### 2.2. Rate Limiting

```python
# gateway/middleware/rate_limit.py
from fastapi import Request, HTTPException
from redis import Redis
from datetime import datetime, timedelta

class RateLimiter:
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
    
    async def check_rate_limit(
        self,
        request: Request,
        limit: int = 100,  # requests
        window: int = 60   # seconds
    ):
        # Get client identifier (IP or user_id)
        user_id = request.headers.get("X-User-ID")
        client_id = user_id if user_id else request.client.host
        
        # Create Redis key
        key = f"rate_limit:{client_id}:{datetime.utcnow().strftime('%Y%m%d%H%M')}"
        
        # Increment counter
        current = self.redis.incr(key)
        
        # Set expiry on first request
        if current == 1:
            self.redis.expire(key, window)
        
        # Check limit
        if current > limit:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded",
                headers={"Retry-After": str(window)}
            )
        
        return True

# Usage in gateway
from fastapi import Depends

rate_limiter = RateLimiter(redis_client)

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    await rate_limiter.check_rate_limit(request)
    response = await call_next(request)
    return response
```

### 2.3. API Documentation

Mỗi service expose OpenAPI docs:
- Service URL: `http://service:8000/docs` (Swagger UI)
- OpenAPI JSON: `http://service:8000/openapi.json`

Gateway aggregates tất cả docs:
```python
# gateway/docs.py
@app.get("/docs/openapi.json")
async def aggregated_openapi():
    """Aggregate OpenAPI specs from all services"""
    combined_spec = {
        "openapi": "3.0.0",
        "info": {"title": "E-Commerce API", "version": "1.0.0"},
        "paths": {},
        "components": {"schemas": {}}
    }
    
    async with httpx.AsyncClient() as client:
        for service_name, service_url in SERVICE_REGISTRY.items():
            try:
                response = await client.get(f"{service_url}/openapi.json", timeout=5.0)
                service_spec = response.json()
                
                # Merge paths
                for path, methods in service_spec.get("paths", {}).items():
                    combined_spec["paths"][f"/{service_name}{path}"] = methods
                
                # Merge schemas
                combined_spec["components"]["schemas"].update(
                    service_spec.get("components", {}).get("schemas", {})
                )
            except:
                pass
    
    return combined_spec
```

---

## 3. gRPC (Internal Communication)

### 3.1. Tại Sao gRPC?

**Advantages**:
- **Performance**: Binary protocol, HTTP/2, faster than REST
- **Type Safety**: Protocol Buffers schema
- **Bi-directional Streaming**: Server/client streaming
- **Built-in Code Generation**: Auto-generate client/server code
- **Better for Service-to-Service**: Lower latency, smaller payload

**Use Cases trong hệ thống**:
- API Gateway → Auth Service (validate token)
- Order Service → Inventory Service (check stock)
- Order Service → User Service (get user address)
- Order Service → Product Service (get product details)
- Notification Service → User Service (get user preferences)

### 3.2. Protocol Buffers Definition

```protobuf
// proto/auth_service.proto
syntax = "proto3";

package auth;

service AuthService {
  rpc ValidateToken(ValidateTokenRequest) returns (ValidateTokenResponse);
  rpc GetUserPermissions(GetUserPermissionsRequest) returns (GetUserPermissionsResponse);
  rpc CheckPermission(CheckPermissionRequest) returns (CheckPermissionResponse);
}

message ValidateTokenRequest {
  string token = 1;
}

message ValidateTokenResponse {
  bool valid = 1;
  string user_id = 2;
  repeated string roles = 3;
  string email = 4;
  int64 exp = 5;
}

message GetUserPermissionsRequest {
  string user_id = 1;
}

message GetUserPermissionsResponse {
  repeated string permissions = 1;
}

message CheckPermissionRequest {
  string user_id = 1;
  string resource = 2;
  string action = 3;
}

message CheckPermissionResponse {
  bool allowed = 1;
  string reason = 2;
}
```

```protobuf
// proto/user_service.proto
syntax = "proto3";

package user;

service UserService {
  rpc GetUserProfile(GetUserProfileRequest) returns (GetUserProfileResponse);
  rpc GetDefaultAddress(GetDefaultAddressRequest) returns (GetDefaultAddressResponse);
  rpc ValidateUserExists(ValidateUserExistsRequest) returns (ValidateUserExistsResponse);
}

message GetUserProfileRequest {
  string user_id = 1;
}

message GetUserProfileResponse {
  string user_id = 1;
  string email = 2;
  string first_name = 3;
  string last_name = 4;
  string phone = 5;
  string avatar_url = 6;
}

message Address {
  string id = 1;
  string recipient_name = 2;
  string phone = 3;
  string address_line1 = 4;
  string address_line2 = 5;
  string city = 6;
  string state = 7;
  string postal_code = 8;
  string country = 9;
}

message GetDefaultAddressRequest {
  string user_id = 1;
}

message GetDefaultAddressResponse {
  Address address = 1;
}

message ValidateUserExistsRequest {
  string user_id = 1;
}

message ValidateUserExistsResponse {
  bool exists = 1;
}
```

```protobuf
// proto/inventory_service.proto
syntax = "proto3";

package inventory;

service InventoryService {
  rpc CheckAvailability(CheckAvailabilityRequest) returns (CheckAvailabilityResponse);
  rpc ReserveStock(ReserveStockRequest) returns (ReserveStockResponse);
  rpc ReleaseStock(ReleaseStockRequest) returns (ReleaseStockResponse);
  rpc GetStockLevel(GetStockLevelRequest) returns (GetStockLevelResponse);
}

message StockItem {
  string product_id = 1;
  string product_variant_id = 2;
  int32 quantity = 3;
}

message CheckAvailabilityRequest {
  repeated StockItem items = 1;
}

message CheckAvailabilityResponse {
  bool available = 1;
  repeated StockItem unavailable_items = 2;
}

message ReserveStockRequest {
  string order_id = 1;
  repeated StockItem items = 2;
}

message ReserveStockResponse {
  bool success = 1;
  string reservation_id = 2;
  string error_message = 3;
}

message ReleaseStockRequest {
  string order_id = 1;
}

message ReleaseStockResponse {
  bool success = 1;
}

message GetStockLevelRequest {
  string product_id = 1;
  string product_variant_id = 2;
}

message GetStockLevelResponse {
  int32 available = 1;
  int32 reserved = 2;
  int32 total = 3;
}
```

### 3.3. gRPC Server Implementation (FastAPI)

```python
# services/auth/grpc_server.py
import grpc
from concurrent import futures
import auth_service_pb2
import auth_service_pb2_grpc
import jwt
from datetime import datetime

class AuthServiceServicer(auth_service_pb2_grpc.AuthServiceServicer):
    
    def ValidateToken(self, request, context):
        try:
            payload = jwt.decode(
                request.token,
                SECRET_KEY,
                algorithms=["HS256"]
            )
            
            return auth_service_pb2.ValidateTokenResponse(
                valid=True,
                user_id=payload.get("user_id"),
                roles=payload.get("roles", []),
                email=payload.get("email"),
                exp=payload.get("exp")
            )
        except jwt.ExpiredSignatureError:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details("Token expired")
            return auth_service_pb2.ValidateTokenResponse(valid=False)
        except jwt.InvalidTokenError:
            context.set_code(grpc.StatusCode.UNAUTHENTICATED)
            context.set_details("Invalid token")
            return auth_service_pb2.ValidateTokenResponse(valid=False)
    
    def GetUserPermissions(self, request, context):
        # Query database for user permissions
        permissions = db.get_user_permissions(request.user_id)
        
        return auth_service_pb2.GetUserPermissionsResponse(
            permissions=permissions
        )
    
    def CheckPermission(self, request, context):
        # Check if user has permission
        allowed = db.check_permission(
            request.user_id,
            request.resource,
            request.action
        )
        
        return auth_service_pb2.CheckPermissionResponse(
            allowed=allowed,
            reason="Permission granted" if allowed else "Permission denied"
        )

def serve_grpc():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    auth_service_pb2_grpc.add_AuthServiceServicer_to_server(
        AuthServiceServicer(), server
    )
    server.add_insecure_port('[::]:50051')
    server.start()
    print("gRPC server started on port 50051")
    server.wait_for_termination()

if __name__ == '__main__':
    serve_grpc()
```

### 3.4. gRPC Client Implementation

```python
# services/order/grpc_clients/inventory_client.py
import grpc
import inventory_service_pb2
import inventory_service_pb2_grpc
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class InventoryClient:
    def __init__(self, host: str = "inventory-service", port: int = 50051):
        self.channel = grpc.insecure_channel(f"{host}:{port}")
        self.stub = inventory_service_pb2_grpc.InventoryServiceStub(self.channel)
    
    def check_availability(self, items: List[Dict]) -> bool:
        """Check if all items are available in stock"""
        stock_items = [
            inventory_service_pb2.StockItem(
                product_id=item["product_id"],
                product_variant_id=item.get("product_variant_id", ""),
                quantity=item["quantity"]
            )
            for item in items
        ]
        
        request = inventory_service_pb2.CheckAvailabilityRequest(items=stock_items)
        
        try:
            response = self.stub.CheckAvailability(request, timeout=5.0)
            
            if not response.available:
                logger.warning(f"Stock unavailable for items: {response.unavailable_items}")
            
            return response.available
        
        except grpc.RpcError as e:
            logger.error(f"gRPC error: {e.code()} - {e.details()}")
            raise Exception("Inventory service unavailable")
    
    def reserve_stock(self, order_id: str, items: List[Dict]) -> str:
        """Reserve stock for an order"""
        stock_items = [
            inventory_service_pb2.StockItem(
                product_id=item["product_id"],
                product_variant_id=item.get("product_variant_id", ""),
                quantity=item["quantity"]
            )
            for item in items
        ]
        
        request = inventory_service_pb2.ReserveStockRequest(
            order_id=order_id,
            items=stock_items
        )
        
        try:
            response = self.stub.ReserveStock(request, timeout=5.0)
            
            if response.success:
                logger.info(f"Stock reserved for order {order_id}: {response.reservation_id}")
                return response.reservation_id
            else:
                logger.error(f"Failed to reserve stock: {response.error_message}")
                raise Exception(response.error_message)
        
        except grpc.RpcError as e:
            logger.error(f"gRPC error: {e.code()} - {e.details()}")
            raise Exception("Failed to reserve stock")
    
    def release_stock(self, order_id: str) -> bool:
        """Release stock reservation"""
        request = inventory_service_pb2.ReleaseStockRequest(order_id=order_id)
        
        try:
            response = self.stub.ReleaseStock(request, timeout=5.0)
            return response.success
        
        except grpc.RpcError as e:
            logger.error(f"gRPC error: {e.code()} - {e.details()}")
            return False
    
    def close(self):
        self.channel.close()

# Usage in Order Service
inventory_client = InventoryClient()

async def create_order(order_data: dict, user_id: str):
    # 1. Validate items
    items = order_data["items"]
    
    # 2. Check availability via gRPC
    available = inventory_client.check_availability(items)
    if not available:
        raise HTTPException(status_code=400, detail="Some items are out of stock")
    
    # 3. Create order
    order = await db.create_order(order_data, user_id)
    
    # 4. Reserve stock via gRPC
    try:
        reservation_id = inventory_client.reserve_stock(order.id, items)
        order.reservation_id = reservation_id
        await db.save(order)
    except Exception as e:
        # Rollback order
        await db.delete_order(order.id)
        raise HTTPException(status_code=500, detail=str(e))
    
    return order
```

### 3.5. gRPC Connection Pooling & Resilience

```python
# common/grpc_client_pool.py
import grpc
from typing import Dict, Any
from contextlib import contextmanager
import time

class GrpcClientPool:
    def __init__(self):
        self.channels: Dict[str, grpc.Channel] = {}
        self.stubs: Dict[str, Any] = {}
    
    def get_channel(self, service_name: str, host: str, port: int) -> grpc.Channel:
        """Get or create a channel for a service"""
        key = f"{service_name}:{host}:{port}"
        
        if key not in self.channels:
            # Create channel with options
            options = [
                ('grpc.keepalive_time_ms', 10000),
                ('grpc.keepalive_timeout_ms', 5000),
                ('grpc.keepalive_permit_without_calls', True),
                ('grpc.http2.max_pings_without_data', 0),
            ]
            
            self.channels[key] = grpc.insecure_channel(
                f"{host}:{port}",
                options=options
            )
        
        return self.channels[key]
    
    @contextmanager
    def get_stub(self, service_name: str, stub_class: Any, host: str, port: int):
        """Context manager for getting a stub"""
        channel = self.get_channel(service_name, host, port)
        stub = stub_class(channel)
        
        try:
            yield stub
        except grpc.RpcError as e:
            # Handle errors
            if e.code() == grpc.StatusCode.UNAVAILABLE:
                # Retry logic
                time.sleep(0.1)
                raise Exception("Service unavailable")
            raise
    
    def close_all(self):
        """Close all channels"""
        for channel in self.channels.values():
            channel.close()
        self.channels.clear()

# Global pool
grpc_pool = GrpcClientPool()

# Usage
with grpc_pool.get_stub(
    "inventory",
    inventory_service_pb2_grpc.InventoryServiceStub,
    "inventory-service",
    50051
) as stub:
    response = stub.CheckAvailability(request)
```

---

## 4. RabbitMQ (Asynchronous Communication)

### 4.1. Exchange & Queue Design

```
┌─────────────────────────────────────────────────────────────┐
│                    RabbitMQ Topology                         │
└─────────────────────────────────────────────────────────────┘

Exchange: "order.events" (Topic Exchange)
├── Queue: "inventory.order.events"
│   └── Binding: "order.created", "order.cancelled"
│
├── Queue: "payment.order.events"
│   └── Binding: "order.created"
│
├── Queue: "notification.order.events"
│   └── Binding: "order.*"  (all order events)
│
└── Queue: "analytics.order.events"
    └── Binding: "#"  (all events)

Exchange: "payment.events" (Topic Exchange)
├── Queue: "order.payment.events"
│   └── Binding: "payment.completed", "payment.failed"
│
└── Queue: "notification.payment.events"
    └── Binding: "payment.*"

Exchange: "inventory.events" (Topic Exchange)
├── Queue: "product.inventory.events"
│   └── Binding: "inventory.stock.updated"
│
└── Queue: "notification.inventory.events"
    └── Binding: "inventory.low_stock"

Exchange: "user.events" (Topic Exchange)
├── Queue: "notification.user.events"
│   └── Binding: "user.registered"
│
└── Queue: "analytics.user.events"
    └── Binding: "#"
```

### 4.2. Event Schema

```python
# common/events/schemas.py
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any, Dict, Optional
import uuid

class BaseEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0"
    trace_id: Optional[str] = None  # For distributed tracing
    metadata: Dict[str, Any] = {}

class OrderCreatedEvent(BaseEvent):
    event_type: str = "order.created"
    order_id: str
    user_id: str
    total: float
    items: list
    shipping_address: dict

class PaymentCompletedEvent(BaseEvent):
    event_type: str = "payment.completed"
    payment_id: str
    order_id: str
    amount: float
    payment_method: str

class InventoryReservedEvent(BaseEvent):
    event_type: str = "inventory.reserved"
    order_id: str
    reservation_id: str
    items: list

class UserRegisteredEvent(BaseEvent):
    event_type: str = "user.registered"
    user_id: str
    email: str
```

### 4.3. Event Publisher

```python
# common/messaging/publisher.py
import pika
import json
from typing import Any
from common.events.schemas import BaseEvent
import logging

logger = logging.getLogger(__name__)

class EventPublisher:
    def __init__(
        self,
        host: str = "rabbitmq",
        port: int = 5672,
        username: str = "guest",
        password: str = "guest"
    ):
        self.host = host
        self.port = port
        self.credentials = pika.PlainCredentials(username, password)
        self.connection = None
        self.channel = None
        self._connect()
    
    def _connect(self):
        """Establish connection to RabbitMQ"""
        try:
            self.connection = pika.BlockingConnection(
                pika.ConnectionParameters(
                    host=self.host,
                    port=self.port,
                    credentials=self.credentials,
                    heartbeat=600,
                    blocked_connection_timeout=300
                )
            )
            self.channel = self.connection.channel()
            logger.info("Connected to RabbitMQ")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def declare_exchange(self, exchange_name: str, exchange_type: str = "topic"):
        """Declare an exchange"""
        self.channel.exchange_declare(
            exchange=exchange_name,
            exchange_type=exchange_type,
            durable=True
        )
    
    def publish(
        self,
        exchange: str,
        routing_key: str,
        event: BaseEvent,
        priority: int = 0
    ):
        """Publish an event"""
        try:
            # Ensure connection is alive
            if self.connection.is_closed:
                self._connect()
            
            # Serialize event
            message = event.json()
            
            # Publish with properties
            self.channel.basic_publish(
                exchange=exchange,
                routing_key=routing_key,
                body=message,
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Persistent
                    content_type="application/json",
                    priority=priority,
                    message_id=event.event_id,
                    timestamp=int(event.timestamp.timestamp())
                )
            )
            
            logger.info(f"Published event: {event.event_type} to {exchange}/{routing_key}")
        
        except Exception as e:
            logger.error(f"Failed to publish event: {e}")
            raise
    
    def close(self):
        """Close connection"""
        if self.connection and not self.connection.is_closed:
            self.connection.close()

# Singleton instance
publisher = EventPublisher()

# Usage in Order Service
from common.messaging.publisher import publisher
from common.events.schemas import OrderCreatedEvent

async def create_order(order_data: dict, user_id: str):
    # Create order in database
    order = await db.create_order(order_data, user_id)
    
    # Publish event
    event = OrderCreatedEvent(
        order_id=str(order.id),
        user_id=str(user_id),
        total=float(order.total),
        items=[item.dict() for item in order.items],
        shipping_address=order.shipping_address
    )
    
    publisher.publish(
        exchange="order.events",
        routing_key="order.created",
        event=event
    )
    
    return order
```

### 4.4. Event Consumer

```python
# common/messaging/consumer.py
import pika
import json
from typing import Callable, Dict
from common.events.schemas import BaseEvent
import logging
import traceback

logger = logging.getLogger(__name__)

class EventConsumer:
    def __init__(
        self,
        host: str = "rabbitmq",
        port: int = 5672,
        username: str = "guest",
        password: str = "guest",
        queue_name: str = None,
        prefetch_count: int = 10
    ):
        self.host = host
        self.port = port
        self.credentials = pika.PlainCredentials(username, password)
        self.queue_name = queue_name
        self.prefetch_count = prefetch_count
        self.connection = None
        self.channel = None
        self.handlers: Dict[str, Callable] = {}
    
    def _connect(self):
        """Establish connection to RabbitMQ"""
        try:
            self.connection = pika.BlockingConnection(
                pika.ConnectionParameters(
                    host=self.host,
                    port=self.port,
                    credentials=self.credentials,
                    heartbeat=600,
                    blocked_connection_timeout=300
                )
            )
            self.channel = self.connection.channel()
            self.channel.basic_qos(prefetch_count=self.prefetch_count)
            logger.info("Consumer connected to RabbitMQ")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def declare_queue(
        self,
        queue_name: str,
        exchange: str,
        routing_keys: list,
        exchange_type: str = "topic"
    ):
        """Declare queue and bind to exchange"""
        # Declare exchange
        self.channel.exchange_declare(
            exchange=exchange,
            exchange_type=exchange_type,
            durable=True
        )
        
        # Declare queue
        self.channel.queue_declare(
            queue=queue_name,
            durable=True,
            arguments={
                'x-max-priority': 10,  # Priority queue
                'x-message-ttl': 86400000,  # 24 hours TTL
                'x-dead-letter-exchange': f"{exchange}.dlx"  # Dead letter exchange
            }
        )
        
        # Bind queue to exchange with routing keys
        for routing_key in routing_keys:
            self.channel.queue_bind(
                exchange=exchange,
                queue=queue_name,
                routing_key=routing_key
            )
        
        logger.info(f"Queue '{queue_name}' declared and bound to '{exchange}'")
    
    def register_handler(self, event_type: str, handler: Callable):
        """Register a handler function for an event type"""
        self.handlers[event_type] = handler
        logger.info(f"Registered handler for event type: {event_type}")
    
    def _process_message(self, ch, method, properties, body):
        """Process incoming message"""
        try:
            # Parse event
            event_data = json.loads(body)
            event_type = event_data.get("event_type")
            
            logger.info(f"Received event: {event_type} (ID: {event_data.get('event_id')})")
            
            # Find handler
            if event_type in self.handlers:
                handler = self.handlers[event_type]
                
                # Call handler
                handler(event_data)
                
                # Acknowledge message
                ch.basic_ack(delivery_tag=method.delivery_tag)
                logger.info(f"Event {event_type} processed successfully")
            else:
                logger.warning(f"No handler found for event type: {event_type}")
                # Ack anyway to avoid requeue
                ch.basic_ack(delivery_tag=method.delivery_tag)
        
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in message: {e}")
            # Reject and don't requeue (send to DLQ)
            ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        
        except Exception as e:
            logger.error(f"Error processing message: {e}\n{traceback.format_exc()}")
            # Negative ack and requeue (with retry limit)
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
    
    def start_consuming(self):
        """Start consuming messages"""
        self._connect()
        
        logger.info(f"Starting to consume from queue: {self.queue_name}")
        self.channel.basic_consume(
            queue=self.queue_name,
            on_message_callback=self._process_message,
            auto_ack=False
        )
        
        try:
            self.channel.start_consuming()
        except KeyboardInterrupt:
            logger.info("Stopping consumer...")
            self.channel.stop_consuming()
        finally:
            self.close()
    
    def close(self):
        """Close connection"""
        if self.connection and not self.connection.is_closed:
            self.connection.close()

# Usage in Inventory Service
from common.messaging.consumer import EventConsumer

consumer = EventConsumer(queue_name="inventory.order.events")

# Declare queue
consumer.declare_queue(
    queue_name="inventory.order.events",
    exchange="order.events",
    routing_keys=["order.created", "order.cancelled"]
)

# Register handlers
def handle_order_created(event_data: dict):
    """Handle order created event"""
    order_id = event_data["order_id"]
    items = event_data["items"]
    
    # Reserve stock
    inventory_service.reserve_stock(order_id, items)

def handle_order_cancelled(event_data: dict):
    """Handle order cancelled event"""
    order_id = event_data["order_id"]
    
    # Release stock
    inventory_service.release_stock(order_id)

consumer.register_handler("order.created", handle_order_created)
consumer.register_handler("order.cancelled", handle_order_cancelled)

# Start consuming
if __name__ == "__main__":
    consumer.start_consuming()
```

### 4.5. Dead Letter Queue & Retry Logic

```python
# Setup DLQ
def setup_dlq(channel, exchange: str):
    """Setup Dead Letter Queue for failed messages"""
    dlx_name = f"{exchange}.dlx"
    dlq_name = f"{exchange}.dlq"
    
    # Declare DLX
    channel.exchange_declare(
        exchange=dlx_name,
        exchange_type="fanout",
        durable=True
    )
    
    # Declare DLQ
    channel.queue_declare(
        queue=dlq_name,
        durable=True
    )
    
    # Bind DLQ to DLX
    channel.queue_bind(
        exchange=dlx_name,
        queue=dlq_name
    )
    
    logger.info(f"Dead Letter Queue setup complete: {dlq_name}")

# Retry with exponential backoff
def publish_with_retry(publisher, exchange, routing_key, event, max_retries=3):
    """Publish with retry logic"""
    import time
    
    for attempt in range(max_retries):
        try:
            publisher.publish(exchange, routing_key, event)
            return True
        except Exception as e:
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # Exponential backoff
                logger.warning(f"Publish failed (attempt {attempt + 1}/{max_retries}), retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                logger.error(f"Failed to publish after {max_retries} attempts")
                raise
    
    return False
```

---

## 5. Service Communication Patterns

### 5.1. Request-Reply (Sync) via gRPC

```python
# Order Service calls Inventory Service
result = inventory_client.check_availability(items)
if not result:
    raise Exception("Items unavailable")
```

### 5.2. Fire-and-Forget (Async) via RabbitMQ

```python
# Order Service publishes event
publisher.publish("order.events", "order.created", event)
# Không chờ response
```

### 5.3. Request-Reply (Async) via RabbitMQ

```python
# Using reply_to and correlation_id
def rpc_call(request_queue, request_data, timeout=10):
    # Create callback queue
    result = channel.queue_declare(queue='', exclusive=True)
    callback_queue = result.method.queue
    
    # Correlation ID
    corr_id = str(uuid.uuid4())
    
    # Publish request
    channel.basic_publish(
        exchange='',
        routing_key=request_queue,
        properties=pika.BasicProperties(
            reply_to=callback_queue,
            correlation_id=corr_id,
        ),
        body=json.dumps(request_data)
    )
    
    # Wait for response
    response = None
    def on_response(ch, method, props, body):
        if props.correlation_id == corr_id:
            nonlocal response
            response = json.loads(body)
    
    channel.basic_consume(
        queue=callback_queue,
        on_message_callback=on_response,
        auto_ack=True
    )
    
    start_time = time.time()
    while response is None and (time.time() - start_time) < timeout:
        connection.process_data_events()
    
    return response
```

### 5.4. Saga Pattern (Orchestration)

```python
# Order Service as Saga Orchestrator
async def create_order_saga(order_data: dict):
    saga_state = {
        "order_id": None,
        "steps_completed": [],
        "status": "STARTED"
    }
    
    try:
        # Step 1: Create order
        order = await db.create_order(order_data)
        saga_state["order_id"] = str(order.id)
        saga_state["steps_completed"].append("order_created")
        
        # Step 2: Reserve inventory (sync gRPC)
        reservation_id = inventory_client.reserve_stock(order.id, order.items)
        saga_state["steps_completed"].append("inventory_reserved")
        
        # Step 3: Process payment (async event)
        publisher.publish("order.events", "order.created", OrderCreatedEvent(...))
        saga_state["status"] = "PAYMENT_PENDING"
        
        # Save saga state
        await db.save_saga_state(saga_state)
        
        return order
    
    except Exception as e:
        # Compensate
        await compensate_saga(saga_state)
        raise

async def compensate_saga(saga_state: dict):
    """Rollback completed steps"""
    for step in reversed(saga_state["steps_completed"]):
        if step == "inventory_reserved":
            inventory_client.release_stock(saga_state["order_id"])
        elif step == "order_created":
            await db.delete_order(saga_state["order_id"])
```

---

## 6. Service Discovery

### 6.1. Static Configuration (Docker Compose)

```yaml
# docker-compose.yml
services:
  api-gateway:
    environment:
      - AUTH_SERVICE_URL=http://auth-service:8001
      - USER_SERVICE_URL=http://user-service:8002
      - PRODUCT_SERVICE_URL=http://product-service:8003
```

### 6.2. Dynamic Discovery (Consul - Optional)

```python
import consul

# Register service
consul_client = consul.Consul(host='consul', port=8500)
consul_client.agent.service.register(
    name='order-service',
    service_id='order-service-1',
    address='order-service',
    port=8004,
    tags=['api', 'microservice'],
    check=consul.Check.http('http://order-service:8004/health', interval='10s')
)

# Discover service
def get_service_address(service_name: str):
    _, services = consul_client.health.service(service_name, passing=True)
    if services:
        service = services[0]
        return f"http://{service['Service']['Address']}:{service['Service']['Port']}"
    raise Exception(f"Service {service_name} not found")
```

---

## 7. Circuit Breaker Pattern

```python
# common/resilience/circuit_breaker.py
from enum import Enum
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class CircuitState(Enum):
    CLOSED = "closed"  # Normal operation
    OPEN = "open"      # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered

class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: int = 60,  # seconds
        expected_exception: Exception = Exception
    ):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED
    
    def call(self, func, *args, **kwargs):
        """Call function with circuit breaker"""
        if self.state == CircuitState.OPEN:
            if self._should_attempt_reset():
                self.state = CircuitState.HALF_OPEN
                logger.info("Circuit breaker: HALF_OPEN, attempting reset")
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        
        except self.expected_exception as e:
            self._on_failure()
            raise
    
    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.CLOSED
            logger.info("Circuit breaker: CLOSED, service recovered")
    
    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            logger.warning(f"Circuit breaker: OPEN after {self.failure_count} failures")
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        return (
            self.last_failure_time is not None and
            datetime.utcnow() >= self.last_failure_time + timedelta(seconds=self.timeout)
        )

# Usage
inventory_circuit_breaker = CircuitBreaker(failure_threshold=3, timeout=30)

def check_inventory(items):
    return inventory_circuit_breaker.call(
        inventory_client.check_availability,
        items
    )
```

---

## 8. Summary

| Pattern | Use Case | Latency | Reliability | Coupling |
|---------|----------|---------|-------------|----------|
| **REST** | External API | ~50-200ms | Moderate | Loose |
| **gRPC** | Internal critical calls | ~5-20ms | High | Moderate |
| **RabbitMQ** | Async processing | N/A | Very High | Very Loose |

**Recommendations**:
- **REST**: User-facing endpoints qua API Gateway
- **gRPC**: Internal service-to-service synchronous calls
- **RabbitMQ**: Event-driven, background jobs, notifications
- **Circuit Breaker**: Bao quanh tất cả external calls
- **Retry Logic**: Exponential backoff cho transient failures
- **Timeout**: Luôn set timeout cho mọi network calls

