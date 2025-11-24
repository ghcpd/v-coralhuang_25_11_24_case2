Param()
$env:PORT = $env:PORT -or '8000'

Write-Host "[run] Checking if port $env:PORT is in use..."
try {
    $c = Test-NetConnection -ComputerName 127.0.0.1 -Port $env:PORT -WarningAction SilentlyContinue
    if ($c.TcpTestSucceeded) { Write-Host "[run] Port $env:PORT is in use; not starting a new server."; exit 0 }
} catch { }

Write-Host "[run] Starting server on 0.0.0.0:$env:PORT"
Start-Process -NoNewWindow -FilePath python -ArgumentList "manage.py runserver 0.0.0.0:$env:PORT"
Write-Host "[run] Server started (check http://127.0.0.1:$env:PORT)"
