#!/usr/bin/env bash
set -euo pipefail

PORT=${PORT:-8000}
if lsof -iTCP -sTCP:LISTEN -n -P | grep -q ":$PORT"; then
  echo "Port $PORT is in use, assuming server running"
else
  nohup python manage.py runserver 0.0.0.0:$PORT &>/dev/null &
  sleep 1
fi
echo "Server running at http://0.0.0.0:$PORT"
