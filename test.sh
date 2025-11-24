#!/bin/bash
# test.sh - Cross-platform test script for Bash
# Runs the test suite with various configurations

set -e  # Exit on error

echo "========================================="
echo "Test Script - Warmup Fix Project"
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
echo ""

# Run Django tests
echo "========================================="
echo "Running Django/pytest tests..."
echo "========================================="
echo ""

# Ensure ENABLE_DB_WARMUP is not set for default tests
unset ENABLE_DB_WARMUP

if command -v pytest &> /dev/null; then
    pytest tests/test_warmup_simple.py -v
else
    $PYTHON_CMD -m pytest tests/test_warmup_simple.py -v
fi

echo ""
echo "========================================="
echo "Testing with ENABLE_DB_WARMUP flag..."
echo "========================================="
echo ""

# Test with warmup flag enabled (should still pass with mock)
export ENABLE_DB_WARMUP=1
if command -v pytest &> /dev/null; then
    pytest tests/test_warmup_simple.py::TestMySQLWarmup -v
else
    $PYTHON_CMD -m pytest tests/test_warmup_simple.py::TestMySQLWarmup -v
fi

# Unset flag
unset ENABLE_DB_WARMUP

echo ""
echo "========================================="
echo "Testing graceful failure scenarios..."
echo "========================================="
echo ""

# Test graceful failure
if command -v pytest &> /dev/null; then
    pytest tests/test_warmup_simple.py::TestGracefulFailure -v
else
    $PYTHON_CMD -m pytest tests/test_warmup_simple.py::TestGracefulFailure -v
fi

echo ""
echo "========================================="
echo "All tests completed successfully!"
echo "========================================="
echo ""
echo "Summary:"
echo "  ✓ SQLite startup does not attempt MySQL connection"
echo "  ✓ MySQL warmup only runs when flag is enabled"
echo "  ✓ Connection failures are handled gracefully"
echo "  ✓ Feature flag controls warmup behavior"
echo ""
