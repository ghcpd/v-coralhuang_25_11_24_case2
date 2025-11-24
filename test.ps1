#!/usr/bin/env pwsh
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ROOT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Definition
Push-Location $ROOT_DIR
try {
    pytest
    $env:ENABLE_DB_WARMUP = '1'
    pytest
} finally {
    Remove-Item Env:ENABLE_DB_WARMUP -ErrorAction SilentlyContinue
    Pop-Location
}
