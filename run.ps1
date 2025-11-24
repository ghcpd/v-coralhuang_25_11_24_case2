# run.ps1 - Start Django development server (PowerShell)
# Works on Windows
# Default port is 8000, override with: $env:PORT=8000

param(
    [int]$Port = 8000
)

# Allow override via environment variable
if ($env:PORT) {
    $Port = [int]$env:PORT
}

Write-Host "===== DB Warmup Fix - Run Server =====" -ForegroundColor Green
Write-Host ""

# Check if port is already in use
$portInUse = $false
try {
    $null = [System.Net.Sockets.TcpClient]::new("localhost", $Port)
    $portInUse = $true
}
catch {
    $portInUse = $false
}

if ($portInUse) {
    Write-Host "ERROR: Port $Port is already in use" -ForegroundColor Red
    exit 1
}

Write-Host "Starting Django development server..."
Write-Host "Server URL: http://localhost:$Port"
Write-Host ""
Write-Host "Press Ctrl+C to stop the server"
Write-Host ""

# Start server
& python manage.py runserver "0.0.0.0:$Port"
