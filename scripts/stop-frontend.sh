#!/bin/bash

# Stop Frontend (Next.js)
# Usage: ./scripts/stop-frontend.sh

echo "🛑 Stopping Frontend..."
echo "========================================"

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

# Kill by PID file
if [ -f "logs/frontend.pid" ]; then
    pid=$(cat logs/frontend.pid)
    echo "Stopping frontend (PID: $pid)..."
    kill $pid 2>/dev/null || echo "  Already stopped"
    rm logs/frontend.pid
else
    echo "No PID file found"
fi

# Also kill any remaining next-server processes on port 4000
pkill -f "next-server.*4000" 2>/dev/null && echo "Cleaned up remaining processes"

echo "========================================"
echo "✅ Frontend stopped!"

