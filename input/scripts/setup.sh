#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REQ="$ROOT_DIR/requirements.txt"

echo "[setup] using root: $ROOT_DIR"

if [ ! -f "$REQ" ]; then
  echo "[setup] creating default requirements.txt"
  cat > "$REQ" <<'REQ'
Django>=4.2
PyMySQL>=1.0
pytest>=7.0
REQ
fi

python -m pip install --upgrade pip || true
python -m pip install -r "$REQ"

echo "[setup] Applying migrations (idempotent)"
if [ -f "$ROOT_DIR/manage.py" ]; then
  python "$ROOT_DIR/manage.py" migrate --noinput || true
else
  echo "[setup] manage.py not found, skipping migrate"
fi

echo "[setup] done"
