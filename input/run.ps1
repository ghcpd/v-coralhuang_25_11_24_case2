Param()
Set-StrictMode -Version Latest

$root = Split-Path -Parent $MyInvocation.MyCommand.Definition
if (-not $env:PORT) { $env:PORT = 8000 }
$port = $env:PORT

Write-Host "Starting Django server on port $port"
python (Join-Path $root 'manage.py') runserver "0.0.0.0:$port"
