#!/bin/bash
# run.sh - Cross-platform run script for Bash
# Starts the Django development server

set -e  # Exit on error

# Default port
PORT=${PORT:-8000}

echo "========================================="
echo "Run Script - Warmup Fix Project"
echo "========================================="

# Check Python is available
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "ERROR: Python not found. Please install Python 3.8 or higher."
    exit 1
fi

# Use python3 if available, otherwise python
PYTHON_CMD="python3"
if ! command -v python3 &> /dev/null; then
    PYTHON_CMD="python"
fi

# Check if port is already in use
if command -v lsof &> /dev/null; then
    if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1 ; then
        echo "WARNING: Port $PORT is already in use"
        echo "The server may already be running, or another process is using the port."
        echo "To use a different port, set PORT environment variable:"
        echo "  export PORT=8001"
        echo "  bash run.sh"
        read -p "Continue anyway? (y/N) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
fi

echo ""
echo "Starting Django development server on port $PORT..."
echo "Feature flag ENABLE_DB_WARMUP: ${ENABLE_DB_WARMUP:-0}"
echo ""

# Run server in background with nohup
nohup $PYTHON_CMD manage.py runserver 0.0.0.0:$PORT > server.log 2>&1 &
SERVER_PID=$!

echo "Server started with PID: $SERVER_PID"
echo "Logs: server.log"
echo ""

# Wait for server to be ready
echo "Waiting for server to be ready..."
MAX_RETRIES=30
RETRY_COUNT=0

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    sleep 1
    
    # Try to connect to health endpoint
    if command -v curl &> /dev/null; then
        if curl -s http://localhost:$PORT/health/ > /dev/null 2>&1; then
            echo ""
            echo "========================================="
            echo "Server is ready!"
            echo "========================================="
            echo ""
            echo "URLs:"
            echo "  Health check: http://localhost:$PORT/health/"
            echo "  Admin: http://localhost:$PORT/admin/"
            echo ""
            echo "To stop the server:"
            echo "  kill $SERVER_PID"
            echo ""
            exit 0
        fi
    elif command -v wget &> /dev/null; then
        if wget -q --spider http://localhost:$PORT/health/ 2>&1; then
            echo ""
            echo "========================================="
            echo "Server is ready!"
            echo "========================================="
            echo ""
            echo "URLs:"
            echo "  Health check: http://localhost:$PORT/health/"
            echo "  Admin: http://localhost:$PORT/admin/"
            echo ""
            echo "To stop the server:"
            echo "  kill $SERVER_PID"
            echo ""
            exit 0
        fi
    else
        # No curl or wget, just wait a bit
        if [ $RETRY_COUNT -eq 5 ]; then
            echo ""
            echo "========================================="
            echo "Server should be ready (curl/wget not available for verification)"
            echo "========================================="
            echo ""
            echo "URLs:"
            echo "  Health check: http://localhost:$PORT/health/"
            echo "  Admin: http://localhost:$PORT/admin/"
            echo ""
            echo "To stop the server:"
            echo "  kill $SERVER_PID"
            echo ""
            exit 0
        fi
    fi
    
    RETRY_COUNT=$((RETRY_COUNT + 1))
    echo -n "."
done

echo ""
echo "WARNING: Server may not have started successfully."
echo "Check server.log for details."
echo ""
echo "To stop the server (if running):"
echo "  kill $SERVER_PID"
echo ""
exit 1
