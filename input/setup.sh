#!/usr/bin/env bash
set -euo pipefail

export PORT=${PORT:-8000}

if [ ! -f requirements.txt ]; then
  cat > requirements.txt <<'REQ'
Django
PyMySQL
pytest
REQ
fi

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py migrate || true

echo "Setup complete"
