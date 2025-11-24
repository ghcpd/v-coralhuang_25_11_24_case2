#!/bin/bash
# setup.sh - Cross-platform setup script for Bash
# Installs dependencies and prepares the Django project

set -e  # Exit on error

echo "========================================="
echo "Setup Script - Warmup Fix Project"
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

echo "Using Python: $PYTHON_CMD"
$PYTHON_CMD --version

# Upgrade pip
echo ""
echo "Upgrading pip..."
$PYTHON_CMD -m pip install --upgrade pip

# Install dependencies
echo ""
echo "Installing dependencies from requirements.txt..."
if [ -f requirements.txt ]; then
    $PYTHON_CMD -m pip install -r requirements.txt
else
    echo "ERROR: requirements.txt not found!"
    exit 1
fi

# Run Django migrations
echo ""
echo "Running Django migrations..."
$PYTHON_CMD manage.py migrate --noinput

# Create initial migrations if needed
echo ""
echo "Creating myapp migrations..."
$PYTHON_CMD manage.py makemigrations myapp --noinput || echo "No new migrations needed"

# Apply myapp migrations
$PYTHON_CMD manage.py migrate myapp --noinput || echo "Migrations already applied"

echo ""
echo "========================================="
echo "Setup completed successfully!"
echo "========================================="
echo ""
echo "Next steps:"
echo "  - Run the server: bash run.sh"
echo "  - Run tests: bash test.sh"
echo "  - Enable warmup: export ENABLE_DB_WARMUP=1"
echo ""
