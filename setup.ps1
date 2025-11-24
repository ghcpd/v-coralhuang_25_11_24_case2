# setup.ps1 - Setup script for Django project (PowerShell)
# Works on Windows
# Installs dependencies and applies migrations

Write-Host "===== DB Warmup Fix - Setup =====" -ForegroundColor Green
Write-Host ""

# Check Python availability
try {
    $pythonCmd = python --version 2>&1 | Out-Null
    $pythonExe = "python"
}
catch {
    Write-Host "ERROR: Python is not installed or not in PATH" -ForegroundColor Red
    exit 1
}

Write-Host "Using: $pythonExe"

# Upgrade pip
Write-Host ""
Write-Host "[1/3] Upgrading pip..." -ForegroundColor Cyan
& $pythonExe -m pip install --upgrade pip | Out-Null

# Install dependencies
Write-Host ""
Write-Host "[2/3] Installing dependencies from requirements.txt..." -ForegroundColor Cyan
if (Test-Path "requirements.txt") {
    & $pythonExe -m pip install -r requirements.txt | Out-Null
} else {
    Write-Host "WARNING: requirements.txt not found. Installing core packages..." -ForegroundColor Yellow
    & $pythonExe -m pip install Django PyMySQL pytest pytest-django | Out-Null
}

# Run migrations (safe to run even if no migrations exist)
Write-Host ""
Write-Host "[3/3] Applying database migrations..." -ForegroundColor Cyan
& $pythonExe manage.py migrate --noinput 2>$null | Out-Null

Write-Host ""
Write-Host "===== Setup Complete =====" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:"
Write-Host "  Run the development server:"
Write-Host "    powershell -File run.ps1"
Write-Host ""
Write-Host "  Run tests:"
Write-Host "    powershell -File test.ps1"
Write-Host ""
