# Kubernetes Deployment

Kubernetes manifests for deploying microservices to production.

## Structure

```
k8s/
├── base/
│   ├── namespace.yaml          # Namespace definition
│   ├── configmap.yaml          # Common configuration
│   └── secrets-example.yaml    # Secret templates (DO NOT commit real secrets!)
├── infrastructure/
│   ├── postgres.yaml           # PostgreSQL StatefulSet
│   ├── redis.yaml              # Redis Deployment
│   └── rabbitmq.yaml           # RabbitMQ Deployment
└── services/
    ├── auth-service.yaml       # Auth Service
    ├── gateway.yaml            # API Gateway
    └── ...                     # Other services
```

## Prerequisites

1. **Kubernetes Cluster**
   - Minikube (local)
   - EKS, GKE, AKS (cloud)
   - K3s (edge)

2. **kubectl** configured to access cluster

3. **Docker images** built and pushed to registry

## Quick Start

### 1. Build Docker Images

```bash
# Build all service images
for service in auth user product order cart payment inventory notification review gateway; do
  cd services/$service
  docker build -t microservices/$service-service:latest .
  cd ../..
done

# Tag for your registry (if using remote)
docker tag microservices/auth-service:latest your-registry.com/auth-service:v1.0.0
```

### 2. Create Secrets

**IMPORTANT**: Never commit secrets to git!

```bash
# Create real secrets (replace with actual values)
kubectl create secret generic database-secrets \
  --from-literal=postgres-password='YOUR_SECURE_PASSWORD' \
  --from-literal=auth-db-url='postgresql+asyncpg://...' \
  --namespace=microservices

kubectl create secret generic jwt-secrets \
  --from-literal=secret-key='YOUR_SECURE_JWT_KEY_MIN_32_CHARS' \
  --namespace=microservices

kubectl create secret generic rabbitmq-secrets \
  --from-literal=password='YOUR_RABBITMQ_PASSWORD' \
  --namespace=microservices
```

### 3. Deploy Infrastructure

```bash
# Create namespace
kubectl apply -f k8s/base/namespace.yaml

# Create configmap
kubectl apply -f k8s/base/configmap.yaml

# Deploy infrastructure
kubectl apply -f k8s/infrastructure/postgres.yaml
kubectl apply -f k8s/infrastructure/redis.yaml
kubectl apply -f k8s/infrastructure/rabbitmq.yaml

# Wait for infrastructure to be ready
kubectl wait --for=condition=ready pod -l app=postgres -n microservices --timeout=300s
kubectl wait --for=condition=ready pod -l app=redis -n microservices --timeout=300s
```

### 4. Deploy Services

```bash
# Deploy all services
kubectl apply -f k8s/services/auth-service.yaml
kubectl apply -f k8s/services/user-service.yaml
kubectl apply -f k8s/services/product-service.yaml
kubectl apply -f k8s/services/order-service.yaml
kubectl apply -f k8s/services/cart-service.yaml
kubectl apply -f k8s/services/payment-service.yaml
kubectl apply -f k8s/services/inventory-service.yaml
kubectl apply -f k8s/services/notification-service.yaml
kubectl apply -f k8s/services/review-service.yaml
kubectl apply -f k8s/services/gateway.yaml

# Or apply all at once
kubectl apply -f k8s/services/
```

### 5. Verify Deployment

```bash
# Check all pods
kubectl get pods -n microservices

# Check services
kubectl get svc -n microservices

# Check deployments
kubectl get deployments -n microservices

# Get gateway external IP
kubectl get svc api-gateway -n microservices
```

### 6. Access Services

```bash
# Via LoadBalancer (if available)
export GATEWAY_IP=$(kubectl get svc api-gateway -n microservices -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
curl http://$GATEWAY_IP/health

# Via Port Forward (for testing)
kubectl port-forward svc/api-gateway 8080:80 -n microservices
curl http://localhost:8080/health
```

## Scaling

### Manual Scaling

```bash
# Scale a specific service
kubectl scale deployment auth-service --replicas=5 -n microservices

# Scale all services
kubectl scale deployment --all --replicas=3 -n microservices
```

### Horizontal Pod Autoscaler (HPA)

```bash
# Create HPA for auth service
kubectl autoscale deployment auth-service \
  --cpu-percent=70 \
  --min=2 \
  --max=10 \
  -n microservices

# Check HPA status
kubectl get hpa -n microservices
```

## Monitoring

### View Logs

```bash
# Tail logs from a service
kubectl logs -f deployment/auth-service -n microservices

# Logs from all pods of a service
kubectl logs -l app=auth-service -n microservices --tail=100

# Logs with timestamps
kubectl logs deployment/auth-service -n microservices --timestamps
```

### Port Forward for Local Access

```bash
# Access Postgres
kubectl port-forward svc/postgres-service 5432:5432 -n microservices

# Access Redis
kubectl port-forward svc/redis-service 6379:6379 -n microservices

# Access RabbitMQ Management
kubectl port-forward svc/rabbitmq-service 15672:15672 -n microservices
```

### Exec into Pods

```bash
# Get shell in auth service
kubectl exec -it deployment/auth-service -n microservices -- /bin/sh

# Run one-off command
kubectl exec deployment/auth-service -n microservices -- env
```

## Updates & Rollbacks

### Rolling Update

```bash
# Update image
kubectl set image deployment/auth-service \
  auth-service=microservices/auth-service:v2.0.0 \
  -n microservices

# Check rollout status
kubectl rollout status deployment/auth-service -n microservices
```

### Rollback

```bash
# Rollback to previous version
kubectl rollout undo deployment/auth-service -n microservices

# Rollback to specific revision
kubectl rollout undo deployment/auth-service --to-revision=2 -n microservices

# Check rollout history
kubectl rollout history deployment/auth-service -n microservices
```

## Troubleshooting

### Pod Issues

```bash
# Describe pod to see events
kubectl describe pod <pod-name> -n microservices

# Get pod logs (previous container if crashed)
kubectl logs <pod-name> -n microservices --previous

# Check pod resource usage
kubectl top pod -n microservices
```

### Service Issues

```bash
# Check service endpoints
kubectl get endpoints -n microservices

# Describe service
kubectl describe svc auth-service -n microservices

# Test service from within cluster
kubectl run test-pod --rm -it --image=curlimages/curl -n microservices -- sh
# Then: curl http://auth-service:8001/health
```

### Network Issues

```bash
# Check network policies
kubectl get networkpolicies -n microservices

# Test DNS resolution
kubectl run test-dns --rm -it --image=busybox -n microservices -- nslookup auth-service
```

## Production Best Practices

### 1. Resource Limits

Always set resource requests and limits:

```yaml
resources:
  requests:
    memory: "256Mi"
    cpu: "250m"
  limits:
    memory: "512Mi"
    cpu: "500m"
```

### 2. Health Checks

Configure liveness and readiness probes:

```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8001
  initialDelaySeconds: 30
  periodSeconds: 10
readinessProbe:
  httpGet:
    path: /health
    port: 8001
  initialDelaySeconds: 10
  periodSeconds: 5
```

### 3. Multiple Replicas

Run at least 2-3 replicas for high availability:

```yaml
replicas: 3
```

### 4. Pod Disruption Budgets

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: auth-service-pdb
  namespace: microservices
spec:
  minAvailable: 1
  selector:
    matchLabels:
      app: auth-service
```

### 5. Network Policies

Restrict network access between services:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: auth-service-policy
  namespace: microservices
spec:
  podSelector:
    matchLabels:
      app: auth-service
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: api-gateway
```

### 6. Security Context

Run containers as non-root:

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 1000
  readOnlyRootFilesystem: true
```

## Helm Chart (Future)

For easier deployment management, consider creating a Helm chart:

```bash
helm create microservices
# Customize values.yaml and templates/
helm install microservices ./microservices-chart
```

## GitOps with ArgoCD (Future)

Deploy using GitOps:

1. Commit k8s manifests to git
2. ArgoCD monitors git repository
3. Automatic sync when changes detected
4. Easy rollback to any previous commit

## Next Steps

1. ✅ Test deployment on Minikube
2. ⬜ Create Helm chart for easier deployment
3. ⬜ Set up monitoring with Prometheus Operator
4. ⬜ Configure Ingress with cert-manager for HTTPS
5. ⬜ Implement Network Policies
6. ⬜ Set up GitOps with ArgoCD
7. ⬜ Add Pod Disruption Budgets
8. ⬜ Configure autoscaling (HPA/VPA)

