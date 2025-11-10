#!/bin/bash

# Restart Frontend (Next.js)
# Usage: ./scripts/restart-frontend.sh

echo "🔄 Restarting Frontend..."

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

# Stop
./scripts/stop-frontend.sh

# Wait a bit
sleep 2

# Start
./scripts/start-frontend.sh

