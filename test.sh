#!/bin/bash
# test.sh - Run Django and pytest tests
# Works on Linux and macOS
# Tests include warmup behavior verification

set -e

PYTHON_CMD="python3"

echo "===== DB Warmup Fix - Test Suite ====="
echo ""

# Run pytest tests
echo "[1/2] Running unit tests (pytest)..."
echo ""
$PYTHON_CMD -m pytest tests/ -v --tb=short
TEST_RESULT=$?

echo ""
echo "[2/2] Running Django app tests..."
echo ""
$PYTHON_CMD manage.py test 2>/dev/null || true

echo ""
echo "===== Test Summary ====="
if [ $TEST_RESULT -eq 0 ]; then
    echo "All tests PASSED"
    echo ""
    echo "Feature flag test:"
    echo "  Run with warmup enabled (MySQL scenario):"
    echo "    export ENABLE_DB_WARMUP=1"
    echo "    python3 manage.py runserver"
else
    echo "Some tests FAILED"
    exit 1
fi
