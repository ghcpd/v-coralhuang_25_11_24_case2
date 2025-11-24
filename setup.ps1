#!/usr/bin/env pwsh
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ROOT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Definition

if (-not (Test-Path "$ROOT_DIR/requirements.txt")) {
    @(
        'Django>=4.2,<5.0'
        'PyMySQL>=1.1'
        'pytest>=7.0'
        'requests>=2.31'
    ) | Set-Content -Path "$ROOT_DIR/requirements.txt"
}

python -m pip install --upgrade pip
python -m pip install -r "$ROOT_DIR/requirements.txt"

if (Test-Path "$ROOT_DIR/manage.py") {
    Push-Location $ROOT_DIR
    try {
        python manage.py migrate
    } catch {
        Write-Warning "migrate failed: $_"
    } finally {
        Pop-Location
    }
}
