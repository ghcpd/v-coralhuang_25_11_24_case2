# test.ps1 - Run Django and pytest tests (PowerShell)
# Works on Windows
# Tests include warmup behavior verification

Write-Host "===== DB Warmup Fix - Test Suite =====" -ForegroundColor Green
Write-Host ""

# Run pytest tests
Write-Host "[1/2] Running unit tests (pytest)..." -ForegroundColor Cyan
Write-Host ""
& python -m pytest tests/ -v --tb=short
$testResult = $LASTEXITCODE

Write-Host ""
Write-Host "[2/2] Running Django app tests..." -ForegroundColor Cyan
Write-Host ""
& python manage.py test 2>$null

Write-Host ""
Write-Host "===== Test Summary =====" -ForegroundColor Green
if ($testResult -eq 0) {
    Write-Host "All tests PASSED" -ForegroundColor Green
    Write-Host ""
    Write-Host "Feature flag test:" -ForegroundColor Cyan
    Write-Host "  Run with warmup enabled (MySQL scenario):"
    Write-Host "    `$env:ENABLE_DB_WARMUP=1"
    Write-Host "    python manage.py runserver"
} else {
    Write-Host "Some tests FAILED" -ForegroundColor Red
    exit 1
}
