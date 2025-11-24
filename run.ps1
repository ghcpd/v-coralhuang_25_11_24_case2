#!/usr/bin/env pwsh
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ROOT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Definition
if (-not $env:PORT) { $env:PORT = '8000' }

function Test-PortOpen {
    param([int]$Port)
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $async = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
        $wait = $async.AsyncWaitHandle.WaitOne(500)
        if ($wait -and $client.Connected) { $client.Close(); return $true }
        $client.Close()
        return $false
    } catch {
        return $false
    }
}

if (Test-PortOpen -Port $env:PORT) {
    Write-Host "Port $($env:PORT) is already in use; assuming server is running at http://localhost:$($env:PORT)"
    exit 0
}

Push-Location $ROOT_DIR
try {
    Write-Host "Starting server on port $env:PORT ..."
    python manage.py runserver 0.0.0.0:$env:PORT
} finally {
    Pop-Location
}
