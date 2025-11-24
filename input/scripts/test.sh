#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "[test] Running pytest"
pytest -q "$ROOT_DIR/tests"

echo "[test] Simulating MySQL warmup attempt (flag enabled)"
ENABLE_DB_WARMUP=1 pytest -q "$ROOT_DIR/tests::test_warmup_failure_logs_warning_and_does_not_raise"
