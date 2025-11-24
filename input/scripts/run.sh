#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT=${PORT:-8000}

echo "[run] Checking if port ${PORT} is already in use..."
python - <<PYCHECK || true
import socket,sys
sock=socket.socket()
try:
    sock.connect(('127.0.0.1', int('${PORT}')))
    print('in-use')
    sys.exit(0)
except Exception:
    print('free')
    sys.exit(1)
PYCHECK

if [ $? -eq 0 ]; then
  echo "[run] Port ${PORT} appears in use; not starting another server."
  exit 0
fi

echo "[run] Starting server on 0.0.0.0:${PORT}"
nohup python "$ROOT_DIR/manage.py" runserver 0.0.0.0:${PORT} >/dev/null 2>&1 &
sleep 1

echo "[run] Server started (check http://127.0.0.1:${PORT})"
