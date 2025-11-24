#!/bin/bash
# run.sh - Start Django development server
# Works on Linux and macOS
# Default port is 8000, override with: export PORT=8000

set -e

PYTHON_CMD="python3"
PORT="${PORT:-8000}"

echo "===== DB Warmup Fix - Run Server ====="
echo ""

# Check if port is already in use (on Linux/macOS)
if command -v lsof &> /dev/null; then
    if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null ; then
        echo "ERROR: Port $PORT is already in use"
        exit 1
    fi
elif command -v netstat &> /dev/null; then
    if netstat -tuln 2>/dev/null | grep -q ":$PORT " ; then
        echo "ERROR: Port $PORT is already in use"
        exit 1
    fi
fi

echo "Starting Django development server..."
echo "Server URL: http://localhost:$PORT"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start server in foreground (easier for development)
$PYTHON_CMD manage.py runserver 0.0.0.0:$PORT

