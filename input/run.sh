#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
: ${PORT:=8000}
export PORT

if lsof -iTCP -sTCP:LISTEN -P | grep -q ":$PORT"; then
  echo "Port $PORT already in use, skipping run"
  exit 0
fi

nohup python "$ROOT_DIR/manage.py" runserver 0.0.0.0:$PORT &>/dev/null &
echo "Started server at http://127.0.0.1:$PORT/"

# Health check
for i in {1..10}; do
  if command -v curl >/dev/null 2>&1; then
    curl -s "http://127.0.0.1:$PORT/" && break || true
    else
    python - <<PY
  import requests
  import time
  import os
  try:
    r = requests.get(f'http://127.0.0.1:{os.environ.get("PORT", "8000")}/')
    print(r.status_code)
  except Exception:
    pass
  PY
  fi
  sleep 1
done
