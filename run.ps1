# run.ps1 - Cross-platform run script for PowerShell
# Starts the Django development server

$ErrorActionPreference = "Stop"

# Default port
if (-not $env:PORT) {
    $env:PORT = "8000"
}
$Port = $env:PORT

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Run Script - Warmup Fix Project" -ForegroundColor Cyan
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

# Check if port is already in use
$portInUse = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($portInUse) {
    Write-Host "WARNING: Port $Port is already in use" -ForegroundColor Yellow
    Write-Host "The server may already be running, or another process is using the port."
    Write-Host "To use a different port, set PORT environment variable:"
    Write-Host "  `$env:PORT=8001"
    Write-Host "  powershell -File run.ps1"
    $continue = Read-Host "Continue anyway? (y/N)"
    if ($continue -ne "y" -and $continue -ne "Y") {
        exit 1
    }
}

Write-Host ""
Write-Host "Starting Django development server on port $Port..." -ForegroundColor Yellow
Write-Host "Feature flag ENABLE_DB_WARMUP: $($env:ENABLE_DB_WARMUP)" -ForegroundColor Gray
Write-Host ""

# Start server in background
$job = Start-Job -ScriptBlock {
    param($pythonCmd, $Port)
    & $pythonCmd manage.py runserver "0.0.0.0:$Port"
} -ArgumentList $pythonCmd, $Port

Write-Host "Server started with Job ID: $($job.Id)" -ForegroundColor Green
Write-Host ""

# Wait for server to be ready
Write-Host "Waiting for server to be ready..." -ForegroundColor Yellow
$maxRetries = 30
$retryCount = 0

while ($retryCount -lt $maxRetries) {
    Start-Sleep -Seconds 1
    
    # Try to connect to health endpoint
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$Port/health/" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Write-Host ""
            Write-Host "=========================================" -ForegroundColor Green
            Write-Host "Server is ready!" -ForegroundColor Green
            Write-Host "=========================================" -ForegroundColor Green
            Write-Host ""
            Write-Host "URLs:"
            Write-Host "  Health check: http://localhost:$Port/health/"
            Write-Host "  Admin: http://localhost:$Port/admin/"
            Write-Host ""
            Write-Host "To view server output:"
            Write-Host "  Receive-Job $($job.Id)"
            Write-Host ""
            Write-Host "To stop the server:"
            Write-Host "  Stop-Job $($job.Id); Remove-Job $($job.Id)"
            Write-Host ""
            exit 0
        }
    } catch {
        # Connection failed, continue waiting
    }
    
    $retryCount++
    Write-Host "." -NoNewline
}

Write-Host ""
Write-Host ""
Write-Host "WARNING: Server may not have started successfully." -ForegroundColor Yellow
Write-Host "Check job output with: Receive-Job $($job.Id)" -ForegroundColor Yellow
Write-Host ""
Write-Host "To stop the server (if running):"
Write-Host "  Stop-Job $($job.Id); Remove-Job $($job.Id)"
Write-Host ""
exit 1
