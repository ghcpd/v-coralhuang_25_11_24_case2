#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

python -m pytest -q "$ROOT_DIR/tests"

echo "Running tests with MySQL warmup flag enabled (simulate failure)"
ENABLE_DB_WARMUP=1 DJANGO_SETTINGS_MODULE=test_settings_mysql python -m pytest -q "$ROOT_DIR/tests"
