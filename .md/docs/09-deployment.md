# Deployment Strategy

## 1. Tổng Quan

Hệ thống support 2 deployment environments:

| Environment | Technology | Use Case | Scalability |
|-------------|-----------|----------|-------------|
| **Development/Testing** | Docker Compose | Local dev, integration testing | Single machine |
| **Production** | Kubernetes (K8s) | Production deployment | Multi-node cluster |

---

## 2. Docker Compose (Development)

### 2.1. Complete Docker Compose File

```yaml
# docker-compose.yml
version: '3.8'

networks:
  microservices-network:
    driver: bridge

volumes:
  postgres_auth_data:
  postgres_user_data:
  postgres_product_data:
  postgres_order_data:
  postgres_cart_data:
  postgres_payment_data:
  postgres_inventory_data:
  postgres_notification_data:
  postgres_review_data:
  redis_data:
  minio_data:
  rabbitmq_data:
  elasticsearch_data:
  prometheus_data:
  grafana_data:

services:
  # ==================== Databases ====================
  
  postgres-auth:
    image: postgres:15-alpine
    container_name: postgres-auth
    environment:
      POSTGRES_DB: auth_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres123
    volumes:
      - postgres_auth_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    networks:
      - microservices-network
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  postgres-user:
    image: postgres:15-alpine
    container_name: postgres-user
    environment:
      POSTGRES_DB: user_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres123
    volumes:
      - postgres_user_data:/var/lib/postgresql/data
    ports:
      - "5433:5432"
    networks:
      - microservices-network

  postgres-product:
    image: postgres:15-alpine
    container_name: postgres-product
    environment:
      POSTGRES_DB: product_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres123
    volumes:
      - postgres_product_data:/var/lib/postgresql/data
    ports:
      - "5434:5432"
    networks:
      - microservices-network

  postgres-order:
    image: postgres:15-alpine
    container_name: postgres-order
    environment:
      POSTGRES_DB: order_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres123
    volumes:
      - postgres_order_data:/var/lib/postgresql/data
    ports:
      - "5435:5432"
    networks:
      - microservices-network

  postgres-cart:
    image: postgres:15-alpine
    container_name: postgres-cart
    environment:
      POSTGRES_DB: cart_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres123
    volumes:
      - postgres_cart_data:/var/lib/postgresql/data
    ports:
      - "5436:5432"
    networks:
      - microservices-network

  postgres-payment:
    image: postgres:15-alpine
    container_name: postgres-payment
    environment:
      POSTGRES_DB: payment_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres123
    volumes:
      - postgres_payment_data:/var/lib/postgresql/data
    ports:
      - "5437:5432"
    networks:
      - microservices-network

  postgres-inventory:
    image: postgres:15-alpine
    container_name: postgres-inventory
    environment:
      POSTGRES_DB: inventory_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres123
    volumes:
      - postgres_inventory_data:/var/lib/postgresql/data
    ports:
      - "5438:5432"
    networks:
      - microservices-network

  postgres-notification:
    image: postgres:15-alpine
    container_name: postgres-notification
    environment:
      POSTGRES_DB: notification_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres123
    volumes:
      - postgres_notification_data:/var/lib/postgresql/data
    ports:
      - "5439:5432"
    networks:
      - microservices-network

  postgres-review:
    image: postgres:15-alpine
    container_name: postgres-review
    environment:
      POSTGRES_DB: review_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres123
    volumes:
      - postgres_review_data:/var/lib/postgresql/data
    ports:
      - "5440:5432"
    networks:
      - microservices-network

  # ==================== Cache & Message Broker ====================
  
  redis:
    image: redis:7-alpine
    container_name: redis
    command: redis-server --appendonly yes --requirepass redispass123
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    networks:
      - microservices-network
    healthcheck:
      test: ["CMD", "redis-cli", "--raw", "incr", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  rabbitmq:
    image: rabbitmq:3-management-alpine
    container_name: rabbitmq
    environment:
      RABBITMQ_DEFAULT_USER: rabbitmq
      RABBITMQ_DEFAULT_PASS: rabbitmq123
      RABBITMQ_DEFAULT_VHOST: /
    ports:
      - "5672:5672"   # AMQP
      - "15672:15672" # Management UI
      - "15692:15692" # Prometheus metrics
    volumes:
      - rabbitmq_data:/var/lib/rabbitmq
    networks:
      - microservices-network
    healthcheck:
      test: rabbitmq-diagnostics -q ping
      interval: 30s
      timeout: 10s
      retries: 5

  # ==================== Object Storage ====================
  
  minio:
    image: minio/minio:latest
    container_name: minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin123
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - minio_data:/data
    networks:
      - microservices-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 30s
      timeout: 20s
      retries: 3

  # ==================== Microservices ====================
  
  api-gateway:
    build:
      context: ./services/gateway
      dockerfile: Dockerfile
    container_name: api-gateway
    environment:
      - SERVICE_NAME=api-gateway
      - PORT=8000
      - JWT_SECRET_KEY=your-secret-key-here
      - AUTH_SERVICE_URL=http://auth-service:8001
      - USER_SERVICE_URL=http://user-service:8002
      - PRODUCT_SERVICE_URL=http://product-service:8003
      - ORDER_SERVICE_URL=http://order-service:8004
      - REDIS_URL=redis://redis:6379
      - LOG_LEVEL=INFO
    ports:
      - "8000:8000"
    depends_on:
      - redis
      - rabbitmq
    networks:
      - microservices-network
    restart: unless-stopped

  auth-service:
    build:
      context: ./services/auth
      dockerfile: Dockerfile
    container_name: auth-service
    environment:
      - SERVICE_NAME=auth-service
      - PORT=8001
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-auth:5432/auth_db
      - REDIS_URL=redis://:redispass123@redis:6379/0
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
      - JWT_SECRET_KEY=your-secret-key-here
      - JAEGER_HOST=jaeger
      - LOG_LEVEL=INFO
    ports:
      - "8001:8001"
      - "50051:50051"  # gRPC
    depends_on:
      - postgres-auth
      - redis
      - rabbitmq
    networks:
      - microservices-network
    restart: unless-stopped

  user-service:
    build:
      context: ./services/user
      dockerfile: Dockerfile
    container_name: user-service
    environment:
      - SERVICE_NAME=user-service
      - PORT=8002
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-user:5432/user_db
      - REDIS_URL=redis://:redispass123@redis:6379/1
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
      - MINIO_ENDPOINT=minio:9000
      - MINIO_ACCESS_KEY=minioadmin
      - MINIO_SECRET_KEY=minioadmin123
      - JAEGER_HOST=jaeger
      - LOG_LEVEL=INFO
    ports:
      - "8002:8002"
      - "50052:50052"  # gRPC
    depends_on:
      - postgres-user
      - redis
      - rabbitmq
      - minio
    networks:
      - microservices-network
    restart: unless-stopped

  product-service:
    build:
      context: ./services/product
      dockerfile: Dockerfile
    container_name: product-service
    environment:
      - SERVICE_NAME=product-service
      - PORT=8003
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-product:5432/product_db
      - REDIS_URL=redis://:redispass123@redis:6379/2
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
      - MINIO_ENDPOINT=minio:9000
      - MINIO_ACCESS_KEY=minioadmin
      - MINIO_SECRET_KEY=minioadmin123
      - JAEGER_HOST=jaeger
      - LOG_LEVEL=INFO
    ports:
      - "8003:8003"
      - "50053:50053"  # gRPC
    depends_on:
      - postgres-product
      - redis
      - rabbitmq
      - minio
    networks:
      - microservices-network
    restart: unless-stopped

  order-service:
    build:
      context: ./services/order
      dockerfile: Dockerfile
    container_name: order-service
    environment:
      - SERVICE_NAME=order-service
      - PORT=8004
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-order:5432/order_db
      - REDIS_URL=redis://:redispass123@redis:6379/3
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
      - INVENTORY_GRPC_URL=inventory-service:50057
      - PAYMENT_GRPC_URL=payment-service:50056
      - USER_GRPC_URL=user-service:50052
      - JAEGER_HOST=jaeger
      - LOG_LEVEL=INFO
    ports:
      - "8004:8004"
      - "50054:50054"  # gRPC
    depends_on:
      - postgres-order
      - redis
      - rabbitmq
    networks:
      - microservices-network
    restart: unless-stopped

  cart-service:
    build:
      context: ./services/cart
      dockerfile: Dockerfile
    container_name: cart-service
    environment:
      - SERVICE_NAME=cart-service
      - PORT=8005
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-cart:5432/cart_db
      - REDIS_URL=redis://:redispass123@redis:6379/4
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
      - PRODUCT_GRPC_URL=product-service:50053
      - JAEGER_HOST=jaeger
      - LOG_LEVEL=INFO
    ports:
      - "8005:8005"
      - "50055:50055"  # gRPC
    depends_on:
      - postgres-cart
      - redis
      - rabbitmq
    networks:
      - microservices-network
    restart: unless-stopped

  payment-service:
    build:
      context: ./services/payment
      dockerfile: Dockerfile
    container_name: payment-service
    environment:
      - SERVICE_NAME=payment-service
      - PORT=8006
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-payment:5432/payment_db
      - REDIS_URL=redis://:redispass123@redis:6379/5
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
      - STRIPE_API_KEY=sk_test_your_stripe_key
      - JAEGER_HOST=jaeger
      - LOG_LEVEL=INFO
    ports:
      - "8006:8006"
      - "50056:50056"  # gRPC
    depends_on:
      - postgres-payment
      - redis
      - rabbitmq
    networks:
      - microservices-network
    restart: unless-stopped

  inventory-service:
    build:
      context: ./services/inventory
      dockerfile: Dockerfile
    container_name: inventory-service
    environment:
      - SERVICE_NAME=inventory-service
      - PORT=8007
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-inventory:5432/inventory_db
      - REDIS_URL=redis://:redispass123@redis:6379/6
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
      - JAEGER_HOST=jaeger
      - LOG_LEVEL=INFO
    ports:
      - "8007:8007"
      - "50057:50057"  # gRPC
    depends_on:
      - postgres-inventory
      - redis
      - rabbitmq
    networks:
      - microservices-network
    restart: unless-stopped

  notification-service:
    build:
      context: ./services/notification
      dockerfile: Dockerfile
    container_name: notification-service
    environment:
      - SERVICE_NAME=notification-service
      - PORT=8008
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-notification:5432/notification_db
      - REDIS_URL=redis://:redispass123@redis:6379/7
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
      - SMTP_HOST=smtp.gmail.com
      - SMTP_PORT=587
      - SMTP_USER=your-email@gmail.com
      - SMTP_PASSWORD=your-app-password
      - TWILIO_ACCOUNT_SID=your-twilio-sid
      - TWILIO_AUTH_TOKEN=your-twilio-token
      - JAEGER_HOST=jaeger
      - LOG_LEVEL=INFO
    ports:
      - "8008:8008"
    depends_on:
      - postgres-notification
      - redis
      - rabbitmq
    networks:
      - microservices-network
    restart: unless-stopped

  review-service:
    build:
      context: ./services/review
      dockerfile: Dockerfile
    container_name: review-service
    environment:
      - SERVICE_NAME=review-service
      - PORT=8009
      - DATABASE_URL=postgresql://postgres:postgres123@postgres-review:5432/review_db
      - REDIS_URL=redis://:redispass123@redis:6379/8
      - RABBITMQ_URL=amqp://rabbitmq:rabbitmq123@rabbitmq:5672/
      - MINIO_ENDPOINT=minio:9000
      - MINIO_ACCESS_KEY=minioadmin
      - MINIO_SECRET_KEY=minioadmin123
      - JAEGER_HOST=jaeger
      - LOG_LEVEL=INFO
    ports:
      - "8009:8009"
      - "50059:50059"  # gRPC
    depends_on:
      - postgres-review
      - redis
      - rabbitmq
      - minio
    networks:
      - microservices-network
    restart: unless-stopped

  # ==================== Observability ====================
  
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.11.0
    container_name: elasticsearch
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    ports:
      - "9200:9200"
      - "9300:9300"
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data
    networks:
      - microservices-network
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:9200/_cluster/health || exit 1"]
      interval: 30s
      timeout: 10s
      retries: 5

  logstash:
    image: docker.elastic.co/logstash/logstash:8.11.0
    container_name: logstash
    ports:
      - "5044:5044"
      - "5000:5000"
      - "9600:9600"
    volumes:
      - ./config/logstash/logstash.conf:/usr/share/logstash/pipeline/logstash.conf:ro
    environment:
      - "LS_JAVA_OPTS=-Xms256m -Xmx256m"
    depends_on:
      - elasticsearch
    networks:
      - microservices-network

  kibana:
    image: docker.elastic.co/kibana/kibana:8.11.0
    container_name: kibana
    ports:
      - "5601:5601"
    environment:
      ELASTICSEARCH_HOSTS: http://elasticsearch:9200
    depends_on:
      - elasticsearch
    networks:
      - microservices-network

  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./config/prometheus/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./config/prometheus/alerts.yml:/etc/prometheus/alerts.yml:ro
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.enable-lifecycle'
    networks:
      - microservices-network

  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin123
      - GF_USERS_ALLOW_SIGN_UP=false
    volumes:
      - grafana_data:/var/lib/grafana
      - ./config/grafana/provisioning:/etc/grafana/provisioning:ro
    depends_on:
      - prometheus
    networks:
      - microservices-network

  jaeger:
    image: jaegertracing/all-in-one:latest
    container_name: jaeger
    ports:
      - "5775:5775/udp"
      - "6831:6831/udp"
      - "6832:6832/udp"
      - "5778:5778"
      - "16686:16686"
      - "14268:14268"
      - "14250:14250"
      - "9411:9411"
    environment:
      - COLLECTOR_ZIPKIN_HOST_PORT=:9411
      - COLLECTOR_OTLP_ENABLED=true
    networks:
      - microservices-network
```

### 2.2. Docker Commands

```bash
# Build and start all services
docker-compose up --build -d

# View logs
docker-compose logs -f

# View logs for specific service
docker-compose logs -f order-service

# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes all data)
docker-compose down -v

# Scale specific service
docker-compose up -d --scale order-service=3

# Restart service
docker-compose restart order-service

# Check service health
docker-compose ps
```

### 2.3. Service Dockerfile Example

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

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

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
CMD ["sh", "-c", "alembic upgrade head && uvicorn main:app --host 0.0.0.0 --port 8004"]
```

---

## 3. Kubernetes (Production)

### 3.1. Kubernetes Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     Kubernetes Cluster                        │
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │                   Ingress Controller                │    │
│  │            (Nginx / Traefik / Istio)               │    │
│  └───────────────────────┬────────────────────────────┘    │
│                          │                                   │
│  ┌───────────────────────┴────────────────────────────┐    │
│  │                    Services                          │    │
│  │  (ClusterIP, LoadBalancer, NodePort)               │    │
│  └───────────────────────┬────────────────────────────┘    │
│                          │                                   │
│  ┌───────────────────────┴────────────────────────────┐    │
│  │                   Deployments                        │    │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────┐  │    │
│  │  │  Pod    │  │  Pod    │  │  Pod    │  │ Pod │  │    │
│  │  │Gateway  │  │  Auth   │  │  User   │  │ ... │  │    │
│  │  └─────────┘  └─────────┘  └─────────┘  └─────┘  │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              StatefulSets / PVCs                     │    │
│  │  (PostgreSQL, Redis, RabbitMQ, Elasticsearch)       │    │
│  └─────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────┘
```

### 3.2. Namespace Configuration

```yaml
# k8s/namespaces/namespace.yml
apiVersion: v1
kind: Namespace
metadata:
  name: ecommerce
  labels:
    name: ecommerce
---
apiVersion: v1
kind: Namespace
metadata:
  name: ecommerce-staging
  labels:
    name: ecommerce-staging
---
apiVersion: v1
kind: Namespace
metadata:
  name: observability
  labels:
    name: observability
```

### 3.3. ConfigMap & Secrets

```yaml
# k8s/config/configmap.yml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: ecommerce
data:
  LOG_LEVEL: "INFO"
  JAEGER_HOST: "jaeger.observability.svc.cluster.local"
  REDIS_HOST: "redis.ecommerce.svc.cluster.local"
  RABBITMQ_HOST: "rabbitmq.ecommerce.svc.cluster.local"
  MINIO_ENDPOINT: "minio.ecommerce.svc.cluster.local:9000"
---
apiVersion: v1
kind: Secret
metadata:
  name: app-secrets
  namespace: ecommerce
type: Opaque
stringData:
  JWT_SECRET_KEY: "your-super-secret-jwt-key-change-this"
  DATABASE_PASSWORD: "postgres123"
  REDIS_PASSWORD: "redispass123"
  RABBITMQ_PASSWORD: "rabbitmq123"
  MINIO_ACCESS_KEY: "minioadmin"
  MINIO_SECRET_KEY: "minioadmin123"
  STRIPE_API_KEY: "sk_test_your_stripe_key"
  SMTP_PASSWORD: "your-smtp-password"
```

### 3.4. Deployment Example (Order Service)

```yaml
# k8s/deployments/order-service.yml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: order-service
  namespace: ecommerce
  labels:
    app: order-service
    version: v1
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: order-service
  template:
    metadata:
      labels:
        app: order-service
        version: v1
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8004"
        prometheus.io/path: "/metrics"
    spec:
      containers:
      - name: order-service
        image: your-registry/order-service:latest
        imagePullPolicy: Always
        ports:
        - containerPort: 8004
          name: http
          protocol: TCP
        - containerPort: 50054
          name: grpc
          protocol: TCP
        env:
        - name: SERVICE_NAME
          value: "order-service"
        - name: PORT
          value: "8004"
        - name: DATABASE_URL
          value: "postgresql://postgres:$(DATABASE_PASSWORD)@postgres-order:5432/order_db"
        - name: REDIS_URL
          value: "redis://:$(REDIS_PASSWORD)@$(REDIS_HOST):6379/3"
        - name: RABBITMQ_URL
          value: "amqp://rabbitmq:$(RABBITMQ_PASSWORD)@$(RABBITMQ_HOST):5672/"
        - name: JWT_SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: JWT_SECRET_KEY
        - name: DATABASE_PASSWORD
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: DATABASE_PASSWORD
        - name: REDIS_PASSWORD
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: REDIS_PASSWORD
        - name: RABBITMQ_PASSWORD
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: RABBITMQ_PASSWORD
        - name: REDIS_HOST
          valueFrom:
            configMapKeyRef:
              name: app-config
              key: REDIS_HOST
        - name: RABBITMQ_HOST
          valueFrom:
            configMapKeyRef:
              name: app-config
              key: RABBITMQ_HOST
        - name: JAEGER_HOST
          valueFrom:
            configMapKeyRef:
              name: app-config
              key: JAEGER_HOST
        - name: LOG_LEVEL
          valueFrom:
            configMapKeyRef:
              name: app-config
              key: LOG_LEVEL
        resources:
          requests:
            cpu: "200m"
            memory: "256Mi"
          limits:
            cpu: "500m"
            memory: "512Mi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8004
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: 8004
          initialDelaySeconds: 10
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
        securityContext:
          runAsNonRoot: true
          runAsUser: 1000
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: false
---
apiVersion: v1
kind: Service
metadata:
  name: order-service
  namespace: ecommerce
  labels:
    app: order-service
spec:
  type: ClusterIP
  ports:
  - port: 8004
    targetPort: 8004
    protocol: TCP
    name: http
  - port: 50054
    targetPort: 50054
    protocol: TCP
    name: grpc
  selector:
    app: order-service
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: order-service-hpa
  namespace: ecommerce
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: order-service
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 50
        periodSeconds: 60
    scaleUp:
      stabilizationWindowSeconds: 0
      policies:
      - type: Percent
        value: 100
        periodSeconds: 30
      - type: Pods
        value: 2
        periodSeconds: 30
      selectPolicy: Max
```

### 3.5. StatefulSet Example (PostgreSQL)

```yaml
# k8s/statefulsets/postgres-order.yml
apiVersion: v1
kind: Service
metadata:
  name: postgres-order
  namespace: ecommerce
spec:
  clusterIP: None
  ports:
  - port: 5432
    targetPort: 5432
  selector:
    app: postgres-order
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres-order
  namespace: ecommerce
spec:
  serviceName: postgres-order
  replicas: 1
  selector:
    matchLabels:
      app: postgres-order
  template:
    metadata:
      labels:
        app: postgres-order
    spec:
      containers:
      - name: postgres
        image: postgres:15-alpine
        ports:
        - containerPort: 5432
          name: postgres
        env:
        - name: POSTGRES_DB
          value: order_db
        - name: POSTGRES_USER
          value: postgres
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: DATABASE_PASSWORD
        - name: PGDATA
          value: /var/lib/postgresql/data/pgdata
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
        resources:
          requests:
            cpu: "250m"
            memory: "512Mi"
          limits:
            cpu: "1000m"
            memory: "2Gi"
        livenessProbe:
          exec:
            command:
            - pg_isready
            - -U
            - postgres
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          exec:
            command:
            - pg_isready
            - -U
            - postgres
          initialDelaySeconds: 5
          periodSeconds: 5
  volumeClaimTemplates:
  - metadata:
      name: postgres-storage
    spec:
      accessModes: ["ReadWriteOnce"]
      storageClassName: standard
      resources:
        requests:
          storage: 10Gi
```

### 3.6. Ingress Configuration

```yaml
# k8s/ingress/ingress.yml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: ecommerce-ingress
  namespace: ecommerce
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/rate-limit: "100"
spec:
  tls:
  - hosts:
    - api.yourdomain.com
    secretName: ecommerce-tls
  rules:
  - host: api.yourdomain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: api-gateway
            port:
              number: 8000
```

### 3.7. Kubernetes Commands

```bash
# Apply all configurations
kubectl apply -f k8s/namespaces/
kubectl apply -f k8s/config/
kubectl apply -f k8s/statefulsets/
kubectl apply -f k8s/deployments/
kubectl apply -f k8s/ingress/

# View pods
kubectl get pods -n ecommerce

# View services
kubectl get svc -n ecommerce

# View logs
kubectl logs -f deployment/order-service -n ecommerce

# Scale deployment
kubectl scale deployment order-service --replicas=5 -n ecommerce

# Update deployment (rolling update)
kubectl set image deployment/order-service order-service=your-registry/order-service:v2 -n ecommerce

# Rollback deployment
kubectl rollout undo deployment/order-service -n ecommerce

# Check rollout status
kubectl rollout status deployment/order-service -n ecommerce

# Port forward for debugging
kubectl port-forward svc/order-service 8004:8004 -n ecommerce

# Execute command in pod
kubectl exec -it pod/order-service-xxxxx -n ecommerce -- /bin/bash

# View resource usage
kubectl top pods -n ecommerce
kubectl top nodes
```

---

## 4. CI/CD Pipeline

### 4.1. GitHub Actions Workflow

```yaml
# .github/workflows/ci-cd.yml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  test:
    name: Run Tests
    runs-on: ubuntu-latest
    strategy:
      matrix:
        service: [auth, user, product, order, cart, payment, inventory, notification, review]
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        working-directory: ./services/${{ matrix.service }}
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-asyncio
      
      - name: Run tests
        working-directory: ./services/${{ matrix.service }}
        run: |
          pytest --cov=. --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./services/${{ matrix.service }}/coverage.xml

  build:
    name: Build and Push Docker Images
    needs: test
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    strategy:
      matrix:
        service: [auth, user, product, order, cart, payment, inventory, notification, review, gateway]
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2
      
      - name: Log in to Container Registry
        uses: docker/login-action@v2
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Extract metadata
        id: meta
        uses: docker/metadata-action@v4
        with:
          images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-${{ matrix.service }}
          tags: |
            type=sha
            type=ref,event=branch
            type=semver,pattern={{version}}
      
      - name: Build and push
        uses: docker/build-push-action@v4
        with:
          context: ./services/${{ matrix.service }}
          push: true
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  deploy:
    name: Deploy to Kubernetes
    needs: build
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up kubectl
        uses: azure/setup-kubectl@v3
      
      - name: Configure kubectl
        run: |
          echo "${{ secrets.KUBECONFIG }}" | base64 -d > kubeconfig.yml
          export KUBECONFIG=kubeconfig.yml
      
      - name: Update image tags
        run: |
          for service in auth user product order cart payment inventory notification review gateway; do
            kubectl set image deployment/${service}-service \
              ${service}-service=${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-${service}:sha-${{ github.sha }} \
              -n ecommerce
          done
      
      - name: Wait for rollout
        run: |
          for service in auth user product order cart payment inventory notification review gateway; do
            kubectl rollout status deployment/${service}-service -n ecommerce --timeout=5m
          done
```

---

## 5. Deployment Strategies

### 5.1. Rolling Update (Default)

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1        # Create 1 extra pod during update
    maxUnavailable: 0  # No pods unavailable during update
```

### 5.2. Blue-Green Deployment

```yaml
# Deploy new version (green)
kubectl apply -f deployment-green.yml

# Test green deployment
kubectl port-forward svc/order-service-green 8004:8004

# Switch traffic (update service selector)
kubectl patch service order-service -p '{"spec":{"selector":{"version":"green"}}}'

# Cleanup old version (blue)
kubectl delete deployment order-service-blue
```

### 5.3. Canary Deployment

```yaml
# Deploy canary (10% traffic)
kubectl apply -f deployment-canary.yml

# Monitor metrics
# If OK, gradually increase traffic

# Full rollout
kubectl scale deployment order-service-canary --replicas=10
kubectl delete deployment order-service-stable
```

---

## 6. Production Checklist

### Before Deployment:
- [ ] Set up monitoring & alerting
- [ ] Configure backups
- [ ] Set resource limits
- [ ] Enable HTTPS/TLS
- [ ] Configure secrets management
- [ ] Set up CI/CD pipeline
- [ ] Run load tests
- [ ] Prepare rollback plan
- [ ] Document runbooks
- [ ] Configure auto-scaling

### After Deployment:
- [ ] Verify health checks
- [ ] Check logs
- [ ] Monitor metrics
- [ ] Test critical paths
- [ ] Verify backups
- [ ] Update documentation

---

## 7. Summary

| Feature | Docker Compose | Kubernetes |
|---------|---------------|------------|
| **Use Case** | Dev/Test | Production |
| **Scaling** | Manual | Auto (HPA) |
| **High Availability** | No | Yes |
| **Load Balancing** | Basic | Advanced |
| **Rolling Updates** | No | Yes |
| **Health Checks** | Basic | Advanced |
| **Secrets Management** | Files | Built-in |
| **Service Discovery** | DNS | DNS + Labels |
| **Complexity** | Low | High |

**Recommendation**: 
- Development: Docker Compose
- Production: Kubernetes (GKE, EKS, AKS, hoặc self-hosted)

