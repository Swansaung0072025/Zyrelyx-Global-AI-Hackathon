#!/usr/bin/env bash
# ProofGrid - restart the production-settings server and a Cloudflare quick tunnel.
#
# Use this after the VM restarts. It reads the access key from
# .local-deploy/access-key.txt (gitignored). It never prints the key.
# It starts the server on 127.0.0.1:PORT, starts a quick tunnel, writes the
# new public URL to .local-deploy/public-url.txt (or a port-specific file when
# --port is not 8137), and runs public_smoke_test.py.
#
# Options:
#   --dry-run       Print the commands that would run; change nothing.
#   --port N        Use port N instead of 8137.
#   --data-dir DIR  Use DIR for data (default: .local-deploy/data). Use a
#                   throwaway dir for testing so the live database is untouched.
#   -h, --help      Show this help.

set -euo pipefail
umask 077

PORT=8137
DATA_DIR=""
DRY_RUN=0

usage() {
  sed -n '2,15p' "$0"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --port)
      if [ $# -lt 2 ]; then
        echo "Missing value for --port"
        exit 2
      fi
      PORT="$2"
      shift 2
      ;;
    --port=*)
      PORT="${1#*=}"
      shift
      ;;
    --data-dir)
      if [ $# -lt 2 ]; then
        echo "Missing value for --data-dir"
        exit 2
      fi
      DATA_DIR="$2"
      shift 2
      ;;
    --data-dir=*)
      DATA_DIR="${1#*=}"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1"
      usage
      exit 2
      ;;
  esac
done

case "$PORT" in
  ''|*[!0-9]*)
    echo "Port must be a number: $PORT"
    exit 2
    ;;
esac
if [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
  echo "Port out of range: $PORT"
  exit 2
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCAL="$ROOT/.local-deploy"
if [ -z "$DATA_DIR" ]; then
  DATA="$LOCAL/data"
else
  case "$DATA_DIR" in
    /*) DATA="$DATA_DIR" ;;
    *) DATA="$ROOT/$DATA_DIR" ;;
  esac
fi
KEY_FILE="$LOCAL/access-key.txt"

if [ "$PORT" -eq 8137 ]; then
  SUFFIX=""
else
  SUFFIX=".$PORT"
fi
URL_FILE="$LOCAL/public-url${SUFFIX}.txt"
SERVER_PID="$LOCAL/server${SUFFIX}.pid"
TUNNEL_PID="$LOCAL/tunnel${SUFFIX}.pid"
SERVER_LOG="$LOCAL/server${SUFFIX}.log"
TUNNEL_LOG="$LOCAL/tunnel${SUFFIX}.log"

say() {
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] $*"
  else
    echo "$*"
  fi
}

run_or_print() {
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '[dry-run] would run: %s\n' "$*"
  else
    "$@"
  fi
}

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

if [ "$DRY_RUN" -eq 1 ]; then
  say "No processes will be started and no files will be changed."
  say "Would stop processes tracked by $SERVER_PID and $TUNNEL_PID."
  say "Would start the server:"
  printf '  env APP_ENV=production APP_DEBUG=0 PROOFGRID_DEMO_MODE=0 PROOFGRID_DATA_DIR=%s DATABASE_URL=sqlite:////%s/proofgrid.sqlite PROOFGRID_ALLOWED_SOURCE_ROOTS=%s/evaluation/fixtures,%s/uploads PROOFGRID_MAX_WORKFLOWS=5 PROOFGRID_RATE_LIMIT_PER_MINUTE=120 PROOFGRID_TRUST_PROXY_HEADERS=1 PROOFGRID_ACCESS_KEY=<hidden> PYTHONPATH=%s/src %s/.venv/bin/python -m uvicorn proofgrid.api.app:app --host 127.0.0.1 --port %s --workers 1\n' \
    "$DATA" "$DATA" "$ROOT" "$DATA" "$ROOT" "$ROOT" "$PORT"
  say "Would wait up to 60 seconds for http://127.0.0.1:$PORT/health"
  say "Would start the tunnel:"
  printf '  %s tunnel --no-autoupdate --url http://127.0.0.1:%s\n' "$CLOUDFLARED" "$PORT"
  say "Would read the https://...trycloudflare.com URL from $TUNNEL_LOG and write it to $URL_FILE"
  say "Would run: PUBLIC_URL=<url> PROOFGRID_ACCESS_KEY=<hidden> $ROOT/.venv/bin/python $ROOT/public_smoke_test.py"
  exit 0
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

# Wait for /health (require HTTP 200).
for _ in $(seq 1 60); do
  HTTP_CODE="$(curl -s -m 2 -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/health" || true)"
  if [ "$HTTP_CODE" = "200" ]; then
    break
  fi
  if ! kill -0 "$(cat "$SERVER_PID")" 2>/dev/null; then
    echo "The server exited early. See $SERVER_LOG"
    exit 1
  fi
  sleep 1
done
if [ "$(curl -s -m 2 -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/health" || true)" != "200" ]; then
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
echo "URL file: $URL_FILE"

# Give the tunnel hostname a moment to resolve before the smoke test.
sleep 5

# Run the public smoke test with the fresh URL and key. Retry a few times,
# because a freshly created quick tunnel can take a few seconds to resolve.
for attempt in 1 2 3; do
  if PUBLIC_URL="$URL" PROOFGRID_ACCESS_KEY="$KEY" \
       "$ROOT/.venv/bin/python" "$ROOT/public_smoke_test.py"; then
    exit 0
  fi
  if [ "$attempt" -lt 3 ]; then
    echo "Smoke test attempt $attempt failed; retrying in 5 seconds."
    sleep 5
  fi
done
echo "The public smoke test did not pass. See $SERVER_LOG and $TUNNEL_LOG"
exit 1
