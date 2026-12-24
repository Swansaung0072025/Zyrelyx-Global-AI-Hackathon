#!/usr/bin/env bash
# ProofGrid — local run script
# Usage: ./deploy.sh [port] [host]
# Starts the FastAPI app; the SQLite schema is created automatically.

set -euo pipefail

PROOFGRID_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${1:-8137}"
HOST="${2:-127.0.0.1}"
cd "$PROOFGRID_DIR"

if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
elif [ -x ".venv/Scripts/python.exe" ]; then
  PY=".venv/Scripts/python.exe"
else
  echo "No virtual environment found. Create one first:"
  echo "  python3 -m venv .venv && .venv/bin/pip install -e ."
  exit 1
fi

export DATABASE_URL="${DATABASE_URL:-sqlite:///./data/proofgrid.sqlite}"
export PROOFGRID_DEMO_MODE="${PROOFGRID_DEMO_MODE:-1}"

echo "Starting ProofGrid on http://$HOST:$PORT (database: $DATABASE_URL)"
echo "Health check: http://$HOST:$PORT/health"
if [ -n "${PROOFGRID_ACCESS_KEY:-}" ]; then
  echo "Access gate: ON (HTTP Basic user 'proofgrid', or header X-ProofGrid-Key)"
else
  echo "Access gate: OFF (set PROOFGRID_ACCESS_KEY before public exposure)"
fi
exec "$PY" -m uvicorn proofgrid.api.app:app --host "$HOST" --port "$PORT"
