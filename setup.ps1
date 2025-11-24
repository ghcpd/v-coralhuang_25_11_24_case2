# setup.ps1 - Cross-platform setup script for PowerShell
# Installs dependencies and prepares the Django project

$ErrorActionPreference = "Stop"

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Setup Script - Warmup Fix Project" -ForegroundColor Cyan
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

# Upgrade pip
Write-Host ""
Write-Host "Upgrading pip..." -ForegroundColor Yellow
& $pythonCmd -m pip install --upgrade pip

# Install dependencies
Write-Host ""
Write-Host "Installing dependencies from requirements.txt..." -ForegroundColor Yellow
if (Test-Path requirements.txt) {
    & $pythonCmd -m pip install -r requirements.txt
} else {
    Write-Host "ERROR: requirements.txt not found!" -ForegroundColor Red
    exit 1
}

# Run Django migrations
Write-Host ""
Write-Host "Running Django migrations..." -ForegroundColor Yellow
& $pythonCmd manage.py migrate --noinput

# Create initial migrations if needed
Write-Host ""
Write-Host "Creating myapp migrations..." -ForegroundColor Yellow
try {
    & $pythonCmd manage.py makemigrations myapp --noinput
} catch {
    Write-Host "No new migrations needed" -ForegroundColor Gray
}

# Apply myapp migrations
try {
    & $pythonCmd manage.py migrate myapp --noinput
} catch {
    Write-Host "Migrations already applied" -ForegroundColor Gray
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Green
Write-Host "Setup completed successfully!" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:"
Write-Host "  - Run the server: powershell -File run.ps1"
Write-Host "  - Run tests: powershell -File test.ps1"
Write-Host "  - Enable warmup: `$env:ENABLE_DB_WARMUP=1"
Write-Host ""
