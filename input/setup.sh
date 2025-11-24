#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
req_file="$ROOT_DIR/requirements.txt"

if [ ! -f "$req_file" ]; then
  echo "Creating requirements.txt..."
  cat > "$req_file" <<'REQ'
Django>=4.2,<5
PyMySQL>=1.0
pytest>=7.0
requests>=2.0
REQ
fi

python -m pip install --upgrade pip
python -m pip install -r "$req_file"

# Run migrations (safe with sqlite in memory)
if [ -f "$ROOT_DIR/manage.py" ]; then
  python "$ROOT_DIR/manage.py" migrate || true
fi

echo "Setup complete"
