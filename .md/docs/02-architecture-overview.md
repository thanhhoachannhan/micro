# Tổng Quan Kiến Trúc Hệ Thống E-Commerce Microservices

## 1. Sơ Đồ Kiến Trúc Tổng Thể

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           CLIENT LAYER                                  │
│  (Web App, Mobile App, Third-party Integration)                        │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        API GATEWAY (FastAPI)                            │
│  - Rate Limiting                                                        │
│  - JWT Validation                                                       │
│  - Request Routing                                                      │
│  - Load Balancing                                                       │
└───┬─────────────────────────────────────────────────────────────────────┘
    │
    ├───────────────────────────────────────────────────────────┐
    │                                                           │
    ▼                                                           ▼
┌──────────────────────────────────────────┐    ┌──────────────────────────┐
│      SERVICE MESH / DISCOVERY            │    │   OBSERVABILITY STACK    │
│  (Service Registry - Consul/Eureka)      │    │  ┌────────────────────┐  │
└──────────────────────────────────────────┘    │  │  ELK Stack         │  │
                                                │  │  - Elasticsearch   │  │
┌─────────────────────────────────────────────┐ │  │  - Logstash       │  │
│           MICROSERVICES LAYER               │ │  │  - Kibana         │  │
│                                             │ │  └────────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐       │ │  ┌────────────────────┐  │
│  │ Auth Service │  │ User Service │       │ │  │  Prometheus        │  │
│  └──────────────┘  └──────────────┘       │ │  │  + Grafana         │  │
│                                             │ │  └────────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐       │ │  ┌────────────────────┐  │
│  │Product Svc   │  │ Order Service│       │ │  │  Jaeger (Tracing)  │  │
│  └──────────────┘  └──────────────┘       │ │  └────────────────────┘  │
│                                             │ └──────────────────────────┘
│  ┌──────────────┐  ┌──────────────┐       │
│  │ Cart Service │  │Payment Svc   │       │
│  └──────────────┘  └──────────────┘       │
│                                             │
│  ┌──────────────┐  ┌──────────────┐       │
│  │Inventory Svc │  │Notification  │       │
│  └──────────────┘  │   Service    │       │
│                     └──────────────┘       │
└─────────────────────────────────────────────┘
         │                    │
         ▼                    ▼
┌──────────────────┐  ┌──────────────────────┐
│  DATA LAYER      │  │  MESSAGE BROKER      │
│                  │  │                      │
│ ┌──────────────┐ │  │  ┌────────────────┐ │
│ │ PostgreSQL   │ │  │  │   RabbitMQ     │ │
│ │ (Per Service)│ │  │  │   - Exchanges  │ │
│ └──────────────┘ │  │  │   - Queues     │ │
│                  │  │  │   - Bindings   │ │
│ ┌──────────────┐ │  │  └────────────────┘ │
│ │  Redis       │ │  │                      │
│ │  - Cache     │ │  └──────────────────────┘
│ │  - Session   │ │
│ └──────────────┘ │  ┌──────────────────────┐
│                  │  │  STORAGE LAYER       │
│                  │  │                      │
│                  │  │  ┌────────────────┐  │
│                  │  │  │    MinIO       │  │
│                  │  │  │  - Images      │  │
│                  │  │  │  - Documents   │  │
│                  │  │  │  - Assets      │  │
│                  │  │  └────────────────┘  │
└──────────────────┘  └──────────────────────┘
```

## 2. Kiến Trúc Chi Tiết

### 2.1. API Gateway Layer
- **Chức năng**: Điểm vào duy nhất cho tất cả client requests
- **Công nghệ**: FastAPI với CORS, rate limiting
- **Trách nhiệm**:
  - JWT token validation
  - Request routing đến các microservices
  - Rate limiting & throttling
  - API composition (aggregation)
  - Protocol translation (REST to gRPC)
  - Request/Response logging

### 2.2. Microservices Layer
Mỗi service là một FastAPI application độc lập với:
- Database riêng (Database per Service pattern)
- API endpoints (REST)
- gRPC server cho inter-service communication
- Event publishers/subscribers (RabbitMQ)
- Health check endpoints
- Metrics exporters (Prometheus)

### 2.3. Data Layer
- **PostgreSQL**: Primary database cho mỗi service
- **Redis**: 
  - Cache layer (user data, product catalog, session)
  - Rate limiting counters
  - Temporary data storage
  - Pub/Sub for real-time features

### 2.4. Message Broker Layer
- **RabbitMQ**:
  - Event-driven communication
  - Async processing (email, notifications)
  - Order orchestration (Saga pattern)
  - Dead letter queues for failed messages

### 2.5. Storage Layer
- **MinIO**: S3-compatible object storage
  - Product images
  - User avatars
  - Documents (invoices, receipts)
  - Static assets

### 2.6. Observability Stack
- **ELK Stack**: Centralized logging
- **Prometheus + Grafana**: Metrics & dashboards
- **Jaeger**: Distributed tracing

## 3. Luồng Dữ Liệu

### 3.1. Luồng Synchronous (REST/gRPC)

```
Client Request
     │
     ▼
API Gateway
     │
     ├─── JWT Validation (Auth Service - gRPC)
     │
     ├─── Route to Service (REST)
     │
     ▼
Target Service
     │
     ├─── Check Cache (Redis)
     │
     ├─── Query Database (PostgreSQL)
     │
     ├─── Call other services if needed (gRPC)
     │
     ▼
Response to Client
```

**Ví dụ: Get Product Details**
1. Client → API Gateway (GET /api/products/{id})
2. Gateway validates JWT → Auth Service (gRPC)
3. Gateway → Product Service (internal routing)
4. Product Service checks Redis cache
5. If miss: Query PostgreSQL
6. Return response → Client

### 3.2. Luồng Asynchronous (Event-Driven)

```
Service A (Publisher)
     │
     ├─── Business Logic
     │
     ├─── Publish Event to RabbitMQ
     │         Exchange: "order.events"
     │         Routing Key: "order.created"
     │
     ▼
RabbitMQ Exchange
     │
     ├─── Route to multiple queues
     │
     ├─── Queue: "inventory.order.created"
     │         ▼
     │    Inventory Service (Consumer)
     │         - Reserve stock
     │         - Publish "inventory.reserved"
     │
     ├─── Queue: "notification.order.created"
     │         ▼
     │    Notification Service (Consumer)
     │         - Send email to customer
     │         - Send SMS
     │
     ├─── Queue: "payment.order.created"
     │         ▼
     │    Payment Service (Consumer)
     │         - Create payment intent
     │         - Publish "payment.pending"
     │
     └─── Dead Letter Queue (DLQ)
              - Failed messages
              - Retry logic
```

**Ví dụ: Create Order Flow**
1. Client → API Gateway → Order Service (POST /api/orders)
2. Order Service:
   - Validate order data
   - Create order record (status: PENDING)
   - Publish "order.created" event
   - Return order_id to client immediately
3. Event-driven processing (async):
   - Inventory Service: Reserve stock
   - Payment Service: Process payment
   - Notification Service: Send confirmation email
   - Shipping Service: Create shipping label
4. Each service publishes result events
5. Order Service (saga orchestrator) updates order status

### 3.3. Luồng Hybrid (Sync + Async)

**Checkout Flow**:
```
1. [SYNC] Client → Order Service
   - Validate cart
   - gRPC call to Inventory Service (check availability)
   - gRPC call to User Service (get shipping address)
   - Create order (status: PENDING)
   - Return order_id

2. [ASYNC] Order Service publishes "order.created"
   
3. [ASYNC] Payment Service consumes event
   - Process payment
   - Publish "payment.completed" or "payment.failed"

4. [ASYNC] Order Service (Saga Orchestrator)
   - If payment.completed:
     - Update order status → CONFIRMED
     - Publish "order.confirmed"
   - If payment.failed:
     - Compensate: rollback inventory reservation
     - Update order status → FAILED

5. [ASYNC] Notification Service
   - Send email/SMS based on final order status
```

## 4. Patterns & Principles

### 4.1. Design Patterns
- **API Gateway Pattern**: Single entry point
- **Database per Service**: Data isolation
- **Saga Pattern**: Distributed transactions
- **Outbox Pattern**: Reliable event publishing
- **CQRS**: Command Query Responsibility Segregation (cho service có read-heavy)
- **Circuit Breaker**: Fault tolerance
- **Retry Pattern**: Handle transient failures
- **Bulkhead Pattern**: Isolation & resilience

### 4.2. Communication Patterns
- **Sync**: REST (external), gRPC (internal)
- **Async**: RabbitMQ event-driven
- **Cache-Aside**: Redis caching strategy

### 4.3. Data Consistency
- **Eventual Consistency**: Cho distributed transactions
- **Strong Consistency**: Trong single service boundary
- **Saga Pattern**: Cho order processing workflow

## 5. Security Architecture

### 5.1. Authentication Flow
```
1. User Login
   ├─── Client → Auth Service
   ├─── Validate credentials (PostgreSQL)
   ├─── Generate JWT (access + refresh tokens)
   └─── Return tokens

2. Authenticated Request
   ├─── Client → API Gateway (with JWT in header)
   ├─── Gateway validates JWT signature
   ├─── Extract user_id, roles from JWT
   ├─── Forward request with user context
   └─── Target service processes with authorization
```

### 5.2. Authorization
- **RBAC (Role-Based Access Control)**:
  - Roles: ADMIN, SELLER, CUSTOMER, GUEST
  - Permissions: Defined per resource & action
  - Stored in Auth Service database
- **JWT Claims**:
  ```json
  {
    "user_id": "uuid",
    "email": "user@example.com",
    "roles": ["CUSTOMER"],
    "permissions": ["order:create", "cart:manage"],
    "exp": 1234567890
  }
  ```

### 5.3. Service-to-Service Auth
- **mTLS**: Mutual TLS for gRPC
- **API Keys**: For internal service authentication
- **Service Mesh**: Istio/Linkerd for zero-trust networking

## 6. Scalability & Performance

### 6.1. Horizontal Scaling
- **Stateless Services**: Có thể scale bằng cách add replicas
- **Load Balancing**: Nginx/Traefik ở API Gateway
- **Database**: Read replicas, Connection pooling

### 6.2. Caching Strategy
- **Redis Layers**:
  - L1: Application cache (product catalog, user profile)
  - L2: Session cache
  - L3: Rate limiting counters
- **Cache Invalidation**: Event-driven (RabbitMQ)

### 6.3. Performance Optimization
- **Database Indexing**: Proper indexes on frequently queried fields
- **Connection Pooling**: SQLAlchemy async pool
- **Async I/O**: FastAPI async endpoints
- **gRPC**: For low-latency inter-service calls
- **CDN**: For static assets (MinIO + CloudFront)

## 7. Resilience & Fault Tolerance

### 7.1. Failure Handling
- **Circuit Breaker**: Prevent cascade failures
- **Timeout**: All external calls have timeout
- **Retry with Exponential Backoff**: For transient failures
- **Fallback**: Degraded functionality when service down

### 7.2. High Availability
- **Health Checks**: Liveness & readiness probes
- **Auto-scaling**: Based on CPU/Memory/Request rate
- **Multi-AZ Deployment**: For production
- **Backup & Recovery**: Automated database backups

## 8. Technology Stack Summary

| Component | Technology | Purpose |
|-----------|-----------|---------|
| API Gateway | FastAPI | Request routing, auth validation |
| Microservices | FastAPI | Business logic services |
| Database | PostgreSQL | Primary data store (per service) |
| Cache | Redis | Caching, session, rate limiting |
| Message Broker | RabbitMQ | Event-driven communication |
| Object Storage | MinIO | Media & file storage |
| Authentication | PyJWT | JWT generation & validation |
| Logging | ELK Stack | Centralized logging |
| Metrics | Prometheus + Grafana | Monitoring & alerting |
| Tracing | Jaeger | Distributed tracing |
| Container | Docker | Service containerization |
| Orchestration | Docker Compose / K8s | Container orchestration |
| Inter-service RPC | gRPC | High-performance communication |
| API Documentation | OpenAPI/Swagger | Auto-generated API docs |

## 9. Deployment Architecture

### 9.1. Development (Docker Compose)
```
docker-compose.yml
├─── services (12 containers)
├─── databases (PostgreSQL instances)
├─── redis (1 instance)
├─── rabbitmq (1 instance)
├─── minio (1 instance)
├─── elk stack (3 containers)
├─── prometheus (1 container)
├─── grafana (1 container)
└─── jaeger (1 container)
```

### 9.2. Production (Kubernetes)
```
Kubernetes Cluster
├─── Namespaces: dev, staging, production
├─── Deployments: Each service as deployment
├─── Services: ClusterIP, LoadBalancer
├─── Ingress: Nginx Ingress Controller
├─── ConfigMaps: Configuration
├─── Secrets: Sensitive data
├─── StatefulSets: Databases, RabbitMQ
├─── PersistentVolumes: Data persistence
├─── HorizontalPodAutoscaler: Auto-scaling
└─── NetworkPolicies: Security
```

## 10. Monitoring & Observability Strategy

### 10.1. Logging (ELK)
- **Structured Logging**: JSON format
- **Log Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Correlation ID**: Track request across services
- **Log Aggregation**: All services → Logstash → Elasticsearch

### 10.2. Metrics (Prometheus)
- **Business Metrics**: Orders/min, Revenue, Active users
- **System Metrics**: CPU, Memory, Disk I/O
- **Application Metrics**: Request rate, Latency, Error rate
- **Custom Metrics**: Service-specific KPIs

### 10.3. Tracing (Jaeger)
- **Distributed Traces**: End-to-end request flow
- **Span Context**: Propagate trace_id across services
- **Performance Analysis**: Identify bottlenecks
- **Dependency Graph**: Visualize service interactions

### 10.4. Alerting
- **Prometheus Alertmanager**: Define alert rules
- **Alert Channels**: Email, Slack, PagerDuty
- **SLA Monitoring**: Uptime, Response time thresholds
- **Anomaly Detection**: ML-based alerting

## 11. Next Steps

Các tài liệu chi tiết tiếp theo:
1. **Microservices Breakdown**: Chi tiết từng service
2. **Inter-Service Communication**: REST, gRPC, RabbitMQ
3. **Authentication & Authorization**: JWT implementation
4. **Data Consistency**: Saga & Outbox patterns
5. **Storage & Caching**: MinIO & Redis strategies
6. **Observability**: ELK, Prometheus, Jaeger setup
7. **Deployment**: Docker Compose & Kubernetes configs
8. **Testing Strategy**: Unit, Integration, E2E tests
9. **Project Structure**: Code skeleton & examples

