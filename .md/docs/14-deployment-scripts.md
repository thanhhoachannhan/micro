# 14. Deployment Scripts & Service Management

**Complete Scripts for Managing All Services**

---

## 📁 **Available Scripts**

```
scripts/
├── start-all-services.sh      # Start all 10 backend services
├── stop-all-services.sh       # Stop all backend services
├── start-frontend.sh          # Start Next.js frontend
├── stop-frontend.sh           # Stop frontend
└── restart-frontend.sh        # Restart frontend
```

---

## 🚀 **Backend Services Scripts**

### **1. Start All Services** (`start-all-services.sh`)

```bash
#!/bin/bash
# Starts all 10 microservices

# Usage
./scripts/start-all-services.sh
```

**What it does:**
- Starts 10 services: Auth, User, Product, Order, Cart, Payment, Inventory, Notification, Review, Gateway
- Each service runs in background
- Saves PID to `logs/{service}.pid`
- Logs to `logs/{service}.log`
- Uses `uv run uvicorn` for each service

**Ports:**
```
Auth:         8001
User:         8002
Product:      8003
Order:        8004
Cart:         8005
Payment:      8006
Inventory:    8007
Notification: 8008
Review:       8009
Gateway:      3000
```

**Example:**
```bash
$ bash scripts/start-all-services.sh

🚀 Starting All Microservices...
========================================
Starting notification service on port 8008...
Starting inventory service on port 8007...
Starting gateway service on port 3000...
...
========================================
✅ All services started!
```

---

### **2. Stop All Services** (`stop-all-services.sh`)

```bash
#!/bin/bash
# Stops all microservices

# Usage
./scripts/stop-all-services.sh
```

**What it does:**
- Reads PID files from `logs/*.pid`
- Kills each process gracefully
- Removes PID files
- Cleans up

**Example:**
```bash
$ bash scripts/stop-all-services.sh

🛑 Stopping All Microservices...
========================================
Stopping auth (PID: 4328)...
Stopping cart (PID: 4326)...
...
========================================
✅ All services stopped!
```

---

## 🎨 **Frontend Scripts**

### **1. Start Frontend** (`start-frontend.sh`)

```bash
#!/bin/bash
# Starts Next.js frontend on port 4000

# Usage
./scripts/start-frontend.sh
```

**What it does:**
- Checks if `node_modules` exists
- Installs dependencies if needed
- Starts Next.js dev server on **port 4000**
- Saves PID to `logs/frontend.pid`
- Logs to `logs/frontend.log`

**Port:**
```
Frontend: 4000 (avoids Grafana port 3001)
```

**Example:**
```bash
$ bash scripts/start-frontend.sh

🚀 Starting Frontend (Next.js on port 4000)...
========================================
Starting Next.js development server...
========================================
✅ Frontend started!

Access at: http://localhost:4000
Logs: ./logs/frontend.log
PID: 5077
```

---

### **2. Stop Frontend** (`stop-frontend.sh`)

```bash
#!/bin/bash
# Stops Next.js frontend

# Usage
./scripts/stop-frontend.sh
```

**What it does:**
- Reads PID from `logs/frontend.pid`
- Kills frontend process
- Removes PID file
- Cleans up any remaining next-server processes on port 4000

**Example:**
```bash
$ bash scripts/stop-frontend.sh

🛑 Stopping Frontend...
========================================
Stopping frontend (PID: 5077)...
Cleaned up remaining processes
========================================
✅ Frontend stopped!
```

---

### **3. Restart Frontend** (`restart-frontend.sh`)

```bash
#!/bin/bash
# Restarts frontend (useful after code changes)

# Usage
./scripts/restart-frontend.sh
```

**What it does:**
- Calls `stop-frontend.sh`
- Waits 2 seconds
- Calls `start-frontend.sh`

**Use case:**
- After editing frontend code
- After changing .env files
- After npm install new packages

---

## 🔧 **Complete Startup Workflow**

### **Method 1: Full Stack Startup**

```bash
# 1. Start infrastructure (PostgreSQL, Redis, RabbitMQ, MinIO)
docker-compose up -d

# 2. Start observability (ELK, Prometheus, Grafana, Jaeger)
docker-compose -f docker-compose.observability.yml up -d

# 3. Start backend services (all 10 microservices)
bash scripts/start-all-services.sh

# 4. Start frontend (Next.js)
bash scripts/start-frontend.sh

# Wait 10 seconds for everything to start
sleep 10

# 5. Access
# Frontend: http://localhost:4000
# Gateway:  http://localhost:3000
# Grafana:  http://localhost:3001
```

---

### **Method 2: Quick Start (Just App Services)**

```bash
# Infrastructure only (if already running, skip this)
docker-compose up -d

# Start everything
bash scripts/start-all-services.sh
bash scripts/start-frontend.sh

# Access frontend
open http://localhost:4000
```

---

## 🛑 **Complete Shutdown Workflow**

### **Stop Everything**

```bash
# 1. Stop frontend
bash scripts/stop-frontend.sh

# 2. Stop backend services
bash scripts/stop-all-services.sh

# 3. Stop observability (optional, can keep running)
docker-compose -f docker-compose.observability.yml down

# 4. Stop infrastructure (optional)
docker-compose down
```

---

## 📊 **Port Summary**

### **Application Ports**

| Service | Port | Access |
|---------|------|--------|
| **Frontend** | 4000 | http://localhost:4000 |
| **API Gateway** | 3000 | http://localhost:3000 |
| **Auth** | 8001 | Internal |
| **User** | 8002 | Internal |
| **Product** | 8003 | Internal |
| **Order** | 8004 | Internal |
| **Cart** | 8005 | Internal |
| **Payment** | 8006 | Internal |
| **Inventory** | 8007 | Internal |
| **Notification** | 8008 | Internal |
| **Review** | 8009 | Internal |

### **Observability Ports**

| Service | Port | Access |
|---------|------|--------|
| **Grafana** | 3001 | http://localhost:3001 |
| **Kibana** | 5601 | http://localhost:5601 |
| **Prometheus** | 9090 | http://localhost:9090 |
| **Jaeger** | 16686 | http://localhost:16686 |
| **Elasticsearch** | 9200 | http://localhost:9200 |

### **Infrastructure Ports**

| Service | Port | Access |
|---------|------|--------|
| **PostgreSQL** | 5432-5440 | Internal (8 databases) |
| **Redis** | 6379 | Internal |
| **RabbitMQ** | 5672, 15672 | Internal, Management UI |
| **MinIO** | 9000, 9001 | Internal, Console |

---

## 🔍 **Monitoring & Logs**

### **Check Service Status**

```bash
# Check if services are running
ps aux | grep uvicorn

# Check ports
netstat -ano | grep LISTENING | grep -E "(3000|4000|800[1-9])"

# Check PID files
ls -lh logs/*.pid

# Count running services
ls logs/*.pid | wc -l  # Should be 11 (10 backend + 1 frontend)
```

### **View Logs**

```bash
# Backend logs
tail -f logs/auth.log
tail -f logs/gateway.log

# Frontend logs
tail -f logs/frontend.log

# All logs
tail -f logs/*.log

# Error logs only
grep ERROR logs/*.log
```

---

## 🧪 **Testing Scripts**

### **Quick Health Check**

```bash
# Check all backend services
for port in 8001 8002 8003 8004 8005 8006 8007 8008 8009 3000; do
  echo -n "Port $port: "
  curl -s http://localhost:$port/health | head -1 || echo "DOWN"
done

# Check frontend
curl -s http://localhost:4000 | head -5
```

### **Integration Tests**

```bash
# Run service-level tests
cd tests/integration
.venv/Scripts/python test_complete_flow.py

# Run gateway tests
.venv/Scripts/python test_via_gateway.py
```

---

## 🔄 **Development Workflow**

### **Daily Development**

```bash
# Morning: Start everything
docker-compose up -d
bash scripts/start-all-services.sh
bash scripts/start-frontend.sh

# Development work...

# Evening: Stop everything
bash scripts/stop-frontend.sh
bash scripts/stop-all-services.sh
docker-compose down  # Optional, can keep running
```

### **After Code Changes**

**Backend:**
```bash
# Restart specific service
bash scripts/stop-all-services.sh
# Edit code
bash scripts/start-all-services.sh

# Or restart just one service
kill $(cat logs/auth.pid)
cd services/auth
uv run uvicorn main:app --port 8001 > ../../logs/auth.log 2>&1 &
echo $! > ../../logs/auth.pid
```

**Frontend:**
```bash
# Next.js has hot reload, no restart needed!
# But if needed:
bash scripts/restart-frontend.sh
```

---

## 🐛 **Troubleshooting**

### **Issue: Port already in use**

```bash
# Find process using port
netstat -ano | grep :4000
# Or
lsof -i :4000  # macOS/Linux

# Kill process
kill -9 <PID>

# Or use stop script
bash scripts/stop-frontend.sh
```

### **Issue: Services won't start**

```bash
# Check if ports are available
netstat -ano | grep LISTENING | grep -E "800[1-9]|3000"

# Check logs for errors
tail -20 logs/auth.log

# Try restarting
bash scripts/stop-all-services.sh
sleep 5
bash scripts/start-all-services.sh
```

### **Issue: Frontend build errors**

```bash
# Clear Next.js cache
cd frontend
rm -rf .next

# Reinstall dependencies
rm -rf node_modules
npm install

# Restart
cd ..
bash scripts/restart-frontend.sh
```

---

## 📋 **Script Checklist**

### **Before First Run**

- [ ] Docker installed and running
- [ ] `uv` installed (Python environment)
- [ ] Node.js 20.x installed
- [ ] All `.sh` scripts are executable (`chmod +x scripts/*.sh`)

### **Infrastructure**

- [ ] `docker-compose.yml` exists
- [ ] `docker-compose.observability.yml` exists
- [ ] Network created: `docker network create microservices`

### **Services**

- [ ] All 10 services have `pyproject.toml`
- [ ] All services have `main.py`
- [ ] All `.env` files configured

### **Frontend**

- [ ] `frontend/package.json` configured (port 4000)
- [ ] `frontend/.env.local` exists
- [ ] `frontend/node_modules` installed

---

## 🎯 **Quick Commands Reference**

```bash
# === INFRASTRUCTURE ===
docker-compose up -d                                      # Start infra
docker-compose -f docker-compose.observability.yml up -d  # Start observability
docker-compose down                                       # Stop infra

# === BACKEND SERVICES ===
bash scripts/start-all-services.sh    # Start all 10 services
bash scripts/stop-all-services.sh     # Stop all services

# === FRONTEND ===
bash scripts/start-frontend.sh        # Start Next.js (port 4000)
bash scripts/stop-frontend.sh         # Stop frontend
bash scripts/restart-frontend.sh      # Restart frontend

# === HEALTH CHECKS ===
curl http://localhost:3000/health     # Gateway
curl http://localhost:8001/health     # Auth
curl http://localhost:4000            # Frontend

# === LOGS ===
tail -f logs/gateway.log              # Gateway logs
tail -f logs/frontend.log             # Frontend logs
tail -f logs/*.log                    # All logs

# === TESTS ===
cd tests/integration
.venv/Scripts/python test_complete_flow.py    # Service tests
.venv/Scripts/python test_via_gateway.py      # Gateway tests
```

---

## 🏆 **Platform Management Summary**

### **What You Have**

✅ **4 Start Scripts**
- `start-all-services.sh` - Backend (10 services)
- `start-frontend.sh` - Frontend (Next.js)
- Docker Compose - Infrastructure
- Docker Compose - Observability

✅ **3 Stop Scripts**
- `stop-all-services.sh` - Backend
- `stop-frontend.sh` - Frontend
- Docker Compose down

✅ **Logs Management**
- All logs in `logs/` directory
- PID files for process tracking
- Easy to monitor and debug

✅ **Port Management**
- No conflicts
- Clear separation
- Easy to remember

---

## 🎯 **Best Practices**

### **1. Always Use Scripts**
❌ Don't: Manually start each service  
✅ Do: Use `bash scripts/start-all-services.sh`

### **2. Check Logs When Issues Arise**
```bash
tail -f logs/{service}.log
```

### **3. Stop Before Re-deploying**
```bash
bash scripts/stop-all-services.sh
# Make changes
bash scripts/start-all-services.sh
```

### **4. Keep Infrastructure Running**
Infrastructure (PostgreSQL, Redis, etc.) can run 24/7:
```bash
# Start once
docker-compose up -d

# Only restart when needed
docker-compose restart postgres-auth
```

---

## 📖 **Related Documentation**

- **Backend Services**: `.md/docs/01-README.md`
- **Frontend**: `.md/docs/13-frontend-nextjs.md`
- **Observability**: `observability/README.md`
- **Kubernetes**: `k8s/README.md`

---

**All management scripts are production-ready!** ✅

