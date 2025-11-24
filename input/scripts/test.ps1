Param()
Write-Host "[test] Running tests (powershell)"
pytest -q .\tests

Write-Host "[test] Running MySQL warmup simulation (flag enabled)"
$env:ENABLE_DB_WARMUP = '1'
pytest -q .\tests\test_startup_mysql_hardcoded.py::test_warmup_failure_logs_warning_and_does_not_raise
