Param()
Set-StrictMode -Version Latest

$root = Split-Path -Parent $MyInvocation.MyCommand.Definition
$req = Join-Path $root 'requirements.txt'
if (-not (Test-Path $req)) {
    @"
Django>=4.2,<5
PyMySQL>=1.0
pytest>=7.0
requests>=2.0
"@ | Out-File -FilePath $req -Encoding utf8
}

python -m pip install --upgrade pip
python -m pip install -r $req

if (Test-Path (Join-Path $root 'manage.py')) {
    python (Join-Path $root 'manage.py') migrate | Out-Null
}

Write-Host 'Setup complete'
