#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${PORT:-8000}"

# Check if port is already in use (assume server running)
if python - "$PORT" <<'PY'
import socket, sys
port = int(sys.argv[1])
sock = socket.socket()
sock.settimeout(0.5)
try:
    sock.connect(('127.0.0.1', port))
    print('open')
    sys.exit(0)
except Exception:
    sys.exit(1)
finally:
    sock.close()
PY
then
  echo "Port $PORT is already in use; assuming server is running at http://localhost:$PORT"
  exit 0
fi

cd "$ROOT_DIR"
nohup python manage.py runserver 0.0.0.0:"$PORT" > "$ROOT_DIR/server.log" 2>&1 &
SERVER_PID=$!
echo "$SERVER_PID" > "$ROOT_DIR/server.pid"

echo "Starting server on port $PORT (PID $SERVER_PID)..."

# Health check loop (max 30s)
for i in {1..30}; do
  if command -v curl >/dev/null 2>&1; then
    if curl -fsS "http://127.0.0.1:$PORT/" >/dev/null 2>&1; then
      echo "Server is up at http://127.0.0.1:$PORT/"
      exit 0
    fi
  else
    python - "$PORT" <<'PY'
import sys, urllib.request
port = sys.argv[1]
try:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as resp:
        if resp.status == 200:
            sys.exit(0)
except Exception:
    sys.exit(1)
PY
    if [[ $? -eq 0 ]]; then
      echo "Server is up at http://127.0.0.1:$PORT/"
      exit 0
    fi
  fi
  sleep 1
done

echo "Server failed to start within timeout. See server.log for details." >&2
exit 1
