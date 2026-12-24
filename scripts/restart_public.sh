#!/usr/bin/env bash
# ProofGrid - restart the production-settings server and a Cloudflare quick tunnel.
#
# Use this after the VM restarts. It reads the access key from
# .local-deploy/access-key.txt (gitignored). It never prints the key.
# It starts the server on 127.0.0.1:8137, starts a quick tunnel, writes the
# new public URL to .local-deploy/public-url.txt, and runs public_smoke_test.py.

set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCAL="$ROOT/.local-deploy"
DATA="$LOCAL/data"
KEY_FILE="$LOCAL/access-key.txt"
URL_FILE="$LOCAL/public-url.txt"
SERVER_PID="$LOCAL/server.pid"
TUNNEL_PID="$LOCAL/tunnel.pid"
SERVER_LOG="$LOCAL/server.log"
TUNNEL_LOG="$LOCAL/tunnel.log"
PORT=8137

if [ ! -x "$ROOT/.venv/bin/python" ]; then
  echo "No virtual environment at $ROOT/.venv. Create it first:"
  echo "  python3 -m venv .venv && .venv/bin/pip install -e ."
  exit 1
fi

if [ -x "$LOCAL/cloudflared" ]; then
  CLOUDFLARED="$LOCAL/cloudflared"
elif command -v cloudflared >/dev/null 2>&1; then
  CLOUDFLARED="$(command -v cloudflared)"
else
  echo "cloudflared not found. Download it first:"
  echo "  curl -sSL -o $LOCAL/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"
  echo "  chmod +x $LOCAL/cloudflared"
  exit 1
fi

if [ ! -f "$KEY_FILE" ]; then
  echo "No access key at $KEY_FILE."
  echo "Create one first (this file is gitignored and never committed):"
  echo "  mkdir -p $LOCAL/data/uploads"
  echo "  umask 077"
  echo "  python3 -c \"import secrets; print(secrets.token_urlsafe(32))\" > $KEY_FILE"
  exit 1
fi

KEY="$(cat "$KEY_FILE")"
if [ -z "$KEY" ]; then
  echo "The access key file is empty: $KEY_FILE"
  exit 1
fi

mkdir -p "$DATA/uploads" "$LOCAL"

# Stop any process tracked by an old pid file.
for pidfile in "$SERVER_PID" "$TUNNEL_PID"; do
  if [ -f "$pidfile" ]; then
    pid="$(cat "$pidfile" 2>/dev/null || true)"
    if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
      for _ in $(seq 1 20); do
        kill -0 "$pid" 2>/dev/null || break
        sleep 0.5
      done
      kill -9 "$pid" 2>/dev/null || true
    fi
    rm -f "$pidfile"
  fi
done

# Start the app with production settings.
nohup env \
  APP_ENV=production APP_DEBUG=0 PROOFGRID_DEMO_MODE=0 \
  PROOFGRID_DATA_DIR="$DATA" \
  DATABASE_URL="sqlite:////$DATA/proofgrid.sqlite" \
  PROOFGRID_ALLOWED_SOURCE_ROOTS="$ROOT/evaluation/fixtures,$DATA/uploads" \
  PROOFGRID_MAX_WORKFLOWS=5 \
  PROOFGRID_RATE_LIMIT_PER_MINUTE=120 \
  PROOFGRID_TRUST_PROXY_HEADERS=1 \
  PROOFGRID_ACCESS_KEY="$KEY" \
  PYTHONPATH="$ROOT/src" \
  "$ROOT/.venv/bin/python" -m uvicorn proofgrid.api.app:app \
    --host 127.0.0.1 --port "$PORT" --workers 1 \
  >"$SERVER_LOG" 2>&1 &
echo $! > "$SERVER_PID"

# Wait for /health.
for _ in $(seq 1 60); do
  if curl -s -m 2 -o /dev/null "http://127.0.0.1:$PORT/health"; then
    break
  fi
  if ! kill -0 "$(cat "$SERVER_PID")" 2>/dev/null; then
    echo "The server exited early. See $SERVER_LOG"
    exit 1
  fi
  sleep 1
done
if ! curl -s -m 2 -o /dev/null "http://127.0.0.1:$PORT/health"; then
  echo "The server did not become healthy. See $SERVER_LOG"
  exit 1
fi

# Start the quick tunnel.
nohup "$CLOUDFLARED" tunnel --no-autoupdate --url "http://127.0.0.1:$PORT" \
  >"$TUNNEL_LOG" 2>&1 &
echo $! > "$TUNNEL_PID"

URL=""
for _ in $(seq 1 60); do
  URL="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$TUNNEL_LOG" 2>/dev/null | head -n 1 || true)"
  if [ -n "$URL" ]; then
    break
  fi
  if ! kill -0 "$(cat "$TUNNEL_PID")" 2>/dev/null; then
    echo "The tunnel exited early. See $TUNNEL_LOG"
    exit 1
  fi
  sleep 1
done
if [ -z "$URL" ]; then
  echo "The tunnel URL was not found. See $TUNNEL_LOG"
  exit 1
fi

printf '%s\n' "$URL" > "$URL_FILE"
echo "Public URL: $URL"
echo "Access key: $KEY_FILE (send it to judges privately; it is not printed here)"
echo "Server log: $SERVER_LOG"
echo "Tunnel log: $TUNNEL_LOG"

# Run the public smoke test with the fresh URL and key.
PUBLIC_URL="$URL" PROOFGRID_ACCESS_KEY="$KEY" \
  "$ROOT/.venv/bin/python" "$ROOT/public_smoke_test.py"
