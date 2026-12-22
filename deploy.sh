#!/usr/bin/env bash
# ProofGrid — deployment script
# Usage: ./deploy.sh [port]
# Deploys ProofGrid locally with an optional Cloudflare tunnel for public access.

set -euo pipefail

PROOFGRID_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${1:-8137}"

echo "=== ProofGrid Deployment ==="
echo "Directory: $PROOFGRID_DIR"
echo "Port: $PORT"
echo ""

# 1. Verify virtual environment
if [ ! -d "$PROOFGRID_DIR/.venv" ]; then
  echo "Creating virtual environment..."
  cd "$PROOFGRID_DIR"
  uv venv
  uv pip install -e . --no-deps
fi

# 2. Initialize database
echo "Initializing database..."
cd "$PROOFGRID_DIR"
DATABASE_URL="sqlite:///./data/proofgrid.sqlite" .venv/Scripts/python.exe -m proofgrid.cli db init

# 3. Start server
echo "Starting ProofGrid server on port $PORT..."
cd "$PROOFGRID_DIR"
PROOFGRID_DEMO_MODE=1 DATABASE_URL="sqlite:///./data/proofgrid.sqlite" \
  .venv/Scripts/python.exe -m uvicorn proofgrid.api.app:app --port "$PORT" &
SERVER_PID=$!

echo "Server PID: $SERVER_PID"
echo ""
echo "ProofGrid is running at: http://127.0.0.1:$PORT"
echo "Health check: http://127.0.0.1:$PORT/health"
echo ""
echo "To expose publicly via Cloudflare tunnel:"
echo "  cloudflared tunnel --url http://127.0.0.1:$PORT"
echo ""
echo "Press Ctrl+C to stop the server."

wait $SERVER_PID
