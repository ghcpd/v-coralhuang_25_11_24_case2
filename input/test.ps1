Param()
Set-StrictMode -Version Latest

$root = Split-Path -Parent $MyInvocation.MyCommand.Definition
python -m pytest -q (Join-Path $root 'tests')

Write-Host "Running tests with MySQL warmup flag enabled (simulate failure)"
$env:ENABLE_DB_WARMUP = '1'
$env:DJANGO_SETTINGS_MODULE = 'test_settings_mysql'
python -m pytest -q (Join-Path $root 'tests')
