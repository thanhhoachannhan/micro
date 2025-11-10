#!/bin/bash

# Stop All Microservices
# Usage: ./scripts/stop-all-services.sh

echo "🛑 Stopping All Microservices..."
echo "========================================"

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

# Kill processes by PID files
for pidfile in logs/*.pid; do
    if [ -f "$pidfile" ]; then
        service=$(basename "$pidfile" .pid)
        pid=$(cat "$pidfile")
        echo "Stopping $service (PID: $pid)..."
        kill $pid 2>/dev/null || echo "  Already stopped"
        rm "$pidfile"
    fi
done

echo "========================================"
echo "✅ All services stopped!"

