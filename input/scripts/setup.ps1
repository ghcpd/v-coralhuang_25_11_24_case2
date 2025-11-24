Param()
Write-Host "[setup] Running setup.ps1"

if (-not (Test-Path requirements.txt)) {
    Write-Host "[setup] creating default requirements.txt"
    @'
Django>=4.2
PyMySQL>=1.0
pytest>=7.0
'@ | Out-File -FilePath requirements.txt -Encoding UTF8
}

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if (Test-Path .\manage.py) {
    python .\manage.py migrate --noinput
} else {
    Write-Host "[setup] manage.py not found; skipping migrate"
}

Write-Host "[setup] done"
