#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ ! -f "$ROOT_DIR/requirements.txt" ]]; then
  cat > "$ROOT_DIR/requirements.txt" <<'EOF'
Django>=4.2,<5.0
PyMySQL>=1.1
pytest>=7.0
requests>=2.31
EOF
fi

python -m pip install --upgrade pip
python -m pip install -r "$ROOT_DIR/requirements.txt"

if [[ -f "$ROOT_DIR/manage.py" ]]; then
  (cd "$ROOT_DIR" && python manage.py migrate || true)
fi
