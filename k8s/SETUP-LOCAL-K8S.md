# Setup Local Kubernetes Cluster

Bạn cần một Kubernetes cluster để deploy. Có 3 options cho Windows:

---

## Option 1: Docker Desktop Kubernetes (EASIEST) ⭐

### Setup:
1. Mở **Docker Desktop**
2. Go to **Settings** → **Kubernetes**
3. Check ✅ **Enable Kubernetes**
4. Click **Apply & Restart**
5. Đợi ~2-3 phút để Kubernetes start

### Verify:
```bash
kubectl version --client
kubectl cluster-info
kubectl get nodes
```

**Pros:**
- ✅ Easiest to setup (1 click)
- ✅ Tích hợp với Docker Desktop
- ✅ Không cần cài thêm gì

**Cons:**
- ❌ Single node only
- ❌ Dùng nhiều RAM (~2-4GB)

---

## Option 2: Minikube (RECOMMENDED FOR LEARNING)

### Install Minikube:

**Windows (PowerShell as Administrator):**
```powershell
# Download Minikube
New-Item -Path 'c:\' -Name 'minikube' -ItemType Directory -Force
Invoke-WebRequest -OutFile 'c:\minikube\minikube.exe' -Uri 'https://github.com/kubernetes/minikube/releases/latest/download/minikube-windows-amd64.exe' -UseBasicParsing

# Add to PATH (temporary)
$env:Path += ";c:\minikube"

# Or add permanently via System Environment Variables
```

**Or use Chocolatey:**
```bash
choco install minikube
```

### Start Minikube:
```bash
# Start with Docker driver
minikube start --driver=docker --memory=4096 --cpus=2

# Verify
minikube status
kubectl get nodes
```

### Common Commands:
```bash
# Start cluster
minikube start

# Stop cluster
minikube stop

# Delete cluster
minikube delete

# Open dashboard
minikube dashboard

# Get cluster IP
minikube ip

# SSH into node
minikube ssh

# Enable addons
minikube addons enable ingress
minikube addons enable metrics-server
```

**Pros:**
- ✅ Full-featured Kubernetes
- ✅ Nhiều addons (ingress, metrics, etc.)
- ✅ Easy to reset (minikube delete)

**Cons:**
- ❌ Cần cài đặt thêm
- ❌ Slower startup than Docker Desktop

---

## Option 3: K3s/K3d (LIGHTWEIGHT)

### Install K3d:
```powershell
# Using Chocolatey
choco install k3d

# Or download from: https://github.com/k3d-io/k3d/releases
```

### Start K3d:
```bash
# Create cluster
k3d cluster create mycluster

# Verify
kubectl get nodes
```

**Pros:**
- ✅ Very lightweight
- ✅ Fast startup
- ✅ Multiple nodes support

**Cons:**
- ❌ Less documented
- ❌ Some features might differ from standard K8s

---

## Quick Comparison

| Feature | Docker Desktop K8s | Minikube | K3d |
|---------|-------------------|----------|-----|
| **Setup** | ⭐⭐⭐⭐⭐ Easiest | ⭐⭐⭐⭐ Easy | ⭐⭐⭐ Medium |
| **Speed** | ⭐⭐⭐ Medium | ⭐⭐⭐ Medium | ⭐⭐⭐⭐⭐ Fast |
| **RAM** | ~4GB | ~2-4GB | ~1-2GB |
| **Features** | ⭐⭐⭐ Basic | ⭐⭐⭐⭐⭐ Full | ⭐⭐⭐⭐ Good |
| **Multi-node** | ❌ No | ❌ No | ✅ Yes |
| **Best for** | Beginners | Learning | Production-like |

---

## Recommended: Docker Desktop Kubernetes

**Nếu bạn đã có Docker Desktop, đây là option nhanh nhất!**

### Steps:
1. Open Docker Desktop
2. Settings → Kubernetes → ✅ Enable Kubernetes
3. Apply & Restart
4. Wait 2-3 minutes
5. Test: `kubectl get nodes`

### Expected Output:
```
NAME             STATUS   ROLES           AGE   VERSION
docker-desktop   Ready    control-plane   1m    v1.28.2
```

---

## After Setup - Deploy Your Microservices

### 1. Verify Cluster:
```bash
kubectl cluster-info
kubectl get nodes
```

### 2. Create Namespace:
```bash
kubectl apply -f k8s/base/namespace.yaml
```

### 3. Create Secrets:
```bash
# IMPORTANT: Don't use example secrets in production!
kubectl create secret generic database-secrets \
  --from-literal=postgres-password='dev123' \
  --from-literal=auth-db-url='postgresql+asyncpg://postgres:dev123@postgres-service:5432/auth_db' \
  --namespace=microservices

kubectl create secret generic jwt-secrets \
  --from-literal=secret-key='your-super-secret-jwt-key-min-32-chars-long' \
  --namespace=microservices

kubectl create secret generic rabbitmq-secrets \
  --from-literal=password='dev123' \
  --namespace=microservices
```

### 4. Deploy Infrastructure:
```bash
kubectl apply -f k8s/infrastructure/
```

### 5. Deploy Services:
```bash
kubectl apply -f k8s/services/
```

### 6. Check Status:
```bash
kubectl get all -n microservices
kubectl get pods -n microservices -w
```

### 7. Access Services:

**Option A: Port Forward (for testing)**
```bash
# API Gateway
kubectl port-forward svc/api-gateway 8080:80 -n microservices

# Access
curl http://localhost:8080/health
```

**Option B: NodePort (Minikube)**
```bash
minikube service api-gateway -n microservices
```

**Option C: LoadBalancer (Docker Desktop)**
```bash
kubectl get svc api-gateway -n microservices
# Use the EXTERNAL-IP or localhost
```

---

## Troubleshooting

### Issue: kubectl not found
```bash
# Check if kubectl is installed
kubectl version --client

# If not, Docker Desktop should install it
# Or download from: https://kubernetes.io/docs/tasks/tools/install-kubectl-windows/
```

### Issue: Cluster not starting
```bash
# Docker Desktop: Restart Docker Desktop
# Minikube: 
minikube delete
minikube start --driver=docker
```

### Issue: Pods not starting
```bash
# Check logs
kubectl logs <pod-name> -n microservices

# Describe pod
kubectl describe pod <pod-name> -n microservices

# Common issues:
# - Image not found (need to build/push images)
# - Insufficient resources (increase memory/cpu)
# - Secret not found (create secrets first)
```

### Issue: Services not accessible
```bash
# Check service endpoints
kubectl get endpoints -n microservices

# Check if pods are ready
kubectl get pods -n microservices

# Test from within cluster
kubectl run test --rm -it --image=curlimages/curl -n microservices -- sh
# Then: curl http://auth-service:8001/health
```

---

## Next Steps After Cluster is Ready

1. ✅ Install Kubernetes (Docker Desktop/Minikube/K3d)
2. ✅ Verify cluster: `kubectl get nodes`
3. ✅ Create namespace & secrets
4. ✅ Build Docker images for your services
5. ✅ Deploy infrastructure (PostgreSQL, Redis, RabbitMQ)
6. ✅ Deploy microservices
7. ✅ Test with port-forward or LoadBalancer
8. ✅ Monitor with observability stack

---

## For Now: Use Docker Compose Instead

Nếu bạn không muốn setup Kubernetes ngay, bạn có thể tiếp tục dùng Docker Compose:

```bash
# Infrastructure
docker-compose up -d

# Observability
docker-compose -f docker-compose.observability.yml up -d

# Services (manual start với uv)
./scripts/start-all-services.sh
```

**Docker Compose is perfect for development!**  
**Kubernetes is for production deployment.**

---

## Choose Your Path:

### Path 1: Quick Start (Docker Compose) 🚀
- Already working ✅
- Best for development
- Use: `docker-compose up -d`

### Path 2: Production-like (Kubernetes) ☸️
- Install Docker Desktop K8s or Minikube
- Deploy with `kubectl apply`
- Best for learning production deployment

**Bạn chọn path nào?**

