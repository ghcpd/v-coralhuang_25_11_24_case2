#!/bin/bash
# setup.sh - Setup script for Django project
# Works on Linux and macOS
# Installs dependencies and applies migrations

set -e

echo "===== DB Warmup Fix - Setup ====="
echo ""

# Check Python availability
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed or not in PATH"
    exit 1
fi

PYTHON_CMD="python3"
echo "Using: $PYTHON_CMD"

# Upgrade pip
echo ""
echo "[1/3] Upgrading pip..."
$PYTHON_CMD -m pip install --upgrade pip

# Install dependencies
echo ""
echo "[2/3] Installing dependencies from requirements.txt..."
if [ -f "requirements.txt" ]; then
    $PYTHON_CMD -m pip install -r requirements.txt
else
    echo "WARNING: requirements.txt not found. Installing core packages..."
    $PYTHON_CMD -m pip install Django PyMySQL pytest pytest-django
fi

# Run migrations (safe to run even if no migrations exist)
echo ""
echo "[3/3] Applying database migrations..."
$PYTHON_CMD manage.py migrate --noinput 2>/dev/null || true

echo ""
echo "===== Setup Complete ====="
echo ""
echo "Next steps:"
echo "  Run the development server:"
echo "    bash run.sh"
echo ""
echo "  Run tests:"
echo "    bash test.sh"
echo ""
