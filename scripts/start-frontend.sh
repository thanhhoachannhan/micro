#!/bin/bash

# Start Frontend (Next.js)
# Usage: ./scripts/start-frontend.sh

echo "🚀 Starting Frontend (Next.js on port 4000)..."
echo "========================================"

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

# Check if node_modules exists
if [ ! -d "frontend/node_modules" ]; then
    echo "📦 Installing dependencies..."
    cd frontend
    npm install
    cd "$BASE_DIR"
fi

# Start frontend
cd frontend
echo "Starting Next.js development server..."
npm run dev > ../logs/frontend.log 2>&1 &
echo $! > ../logs/frontend.pid

cd "$BASE_DIR"

echo "========================================"
echo "✅ Frontend started!"
echo ""
echo "Access at: http://localhost:4000"
echo "Logs: ./logs/frontend.log"
echo "PID: $(cat logs/frontend.pid)"
echo ""
echo "To stop: ./scripts/stop-frontend.sh"

