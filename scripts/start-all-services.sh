#!/bin/bash

# Start All Microservices
# Usage: ./scripts/start-all-services.sh

echo "🚀 Starting All Microservices..."
echo "========================================"

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

# Array of services with their ports
declare -A SERVICES
SERVICES=(
    ["auth"]=8001
    ["user"]=8002
    ["product"]=8003
    ["order"]=8004
    ["cart"]=8005
    ["payment"]=8006
    ["inventory"]=8007
    ["notification"]=8008
    ["review"]=8009
    ["gateway"]=3000
)

# Start each service in background
for service in "${!SERVICES[@]}"; do
    port=${SERVICES[$service]}
    echo "Starting $service service on port $port..."
    
    cd "services/$service"
    uv run uvicorn main:app --host 0.0.0.0 --port $port > "../../logs/$service.log" 2>&1 &
    echo $! > "../../logs/$service.pid"
    cd "$BASE_DIR"
    
    sleep 1
done

echo "========================================"
echo "✅ All services started!"
echo ""
echo "Check logs in ./logs/ directory"
echo "To stop all services: ./scripts/stop-all-services.sh"

