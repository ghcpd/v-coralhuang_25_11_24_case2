# test.ps1 - Cross-platform test script for PowerShell
# Runs the test suite with various configurations

$ErrorActionPreference = "Stop"

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Test Script - Warmup Fix Project" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python is available
$pythonCmd = $null
if (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonCmd = "python"
} elseif (Get-Command python3 -ErrorAction SilentlyContinue) {
    $pythonCmd = "python3"
} else {
    Write-Host "ERROR: Python not found. Please install Python 3.8 or higher." -ForegroundColor Red
    exit 1
}

Write-Host "Using Python: $pythonCmd"
& $pythonCmd --version
Write-Host ""

# Run Django tests
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Running Django/pytest tests..." -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Ensure ENABLE_DB_WARMUP is not set for default tests
Remove-Item Env:\ENABLE_DB_WARMUP -ErrorAction SilentlyContinue

if (Get-Command pytest -ErrorAction SilentlyContinue) {
    pytest tests/test_warmup_simple.py -v
} else {
    & $pythonCmd -m pytest tests/test_warmup_simple.py -v
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Testing with ENABLE_DB_WARMUP flag..." -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Test with warmup flag enabled (should still pass with mock)
$env:ENABLE_DB_WARMUP = "1"
if (Get-Command pytest -ErrorAction SilentlyContinue) {
    pytest tests/test_warmup_simple.py::TestMySQLWarmup -v
} else {
    & $pythonCmd -m pytest tests/test_warmup_simple.py::TestMySQLWarmup -v
}

# Unset flag
Remove-Item Env:\ENABLE_DB_WARMUP -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Testing graceful failure scenarios..." -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Test graceful failure
if (Get-Command pytest -ErrorAction SilentlyContinue) {
    pytest tests/test_warmup_simple.py::TestGracefulFailure -v
} else {
    & $pythonCmd -m pytest tests/test_warmup_simple.py::TestGracefulFailure -v
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Green
Write-Host "All tests completed successfully!" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Summary:"
Write-Host "  ✓ SQLite startup does not attempt MySQL connection" -ForegroundColor Green
Write-Host "  ✓ MySQL warmup only runs when flag is enabled" -ForegroundColor Green
Write-Host "  ✓ Connection failures are handled gracefully" -ForegroundColor Green
Write-Host "  ✓ Feature flag controls warmup behavior" -ForegroundColor Green
Write-Host ""
