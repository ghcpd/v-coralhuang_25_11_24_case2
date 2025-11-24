# Compatibility Fix: Conditional DB Warmup

## Problem
`myapp.apps.MyAppConfig.ready()` previously opened a hardcoded PyMySQL connection (`1.2.3.4`) on startup. In local/test environments using SQLite this caused timeouts or failures, blocking startup.

## Root Cause
The app ignored Django `DATABASES` and environment differences. No feature flag or backend check was present; external MySQL was always contacted.

## Fix Strategy
- Add opt-in warmup `perform_mysql_warmup()`
- Run warmup only when:
  - `ENABLE_DB_WARMUP` is true (env or setting), **and**
  - `DATABASES['default']['ENGINE']` contains `mysql`
- Use `connect_timeout=1` and non-fatal error handling (log warnings)
- Preserve original failing logic in `myapp/apps_hardcoded.py` for reference

## Before vs After

| Scenario | Before | After |
| --- | --- | --- |
| Startup with SQLite | Fails/hangs contacting hardcoded MySQL | Skips warmup; starts instantly |
| Startup with MySQL + flag OFF | Still contacts hardcoded host | Skips warmup |
| Startup with MySQL + flag ON | Same hardcoded host | Attempts configured MySQL with 1s timeout; failures logged |

## Usage
```bash
bash setup.sh
bash run.sh  # PORT defaults to 8000
# or
powershell -File setup.ps1
powershell -File run.ps1
```

Environment variables:
- `ENABLE_DB_WARMUP=1` to enable warmup
- `DJANGO_DB_ENGINE`, `DJANGO_DB_NAME`, `DJANGO_DB_USER`, `DJANGO_DB_PASSWORD`, `DJANGO_DB_HOST`, `DJANGO_DB_PORT` to configure database (default is SQLite)
- `PORT` for `run.sh` / `run.ps1` (default 8000)

## Feature Flag
Warmup is disabled by default. Enable via:
```bash
export ENABLE_DB_WARMUP=1
# or
set ENABLE_DB_WARMUP=1  # Windows CMD
$env:ENABLE_DB_WARMUP = '1'  # PowerShell
```

## Testing
```bash
bash test.sh
# or
powershell -File test.ps1
```
Tests cover:
1. SQLite startup does **not** attempt PyMySQL
2. Warmup runs only when engine is MySQL **and** flag enabled
3. Connection failures are logged, not raised
4. Flag disabled even with MySQL engine → no attempt
5. Warmup logs `[DB-WARMUP]` marker

## Docker Usage
```bash
docker build -t warmup-fix .
docker run --rm warmup-fix
```

## Files
- `myapp/apps.py` — conditional warmup implementation
- `myapp/apps_hardcoded.py` — original failing version (reference)
- `tests/` — warmup behavior tests
- `setup.*` / `run.*` / `test.*` — scripts for Bash & PowerShell
- `Dockerfile` — containerized test runner

## Notes
- Defaults to SQLite for local/dev
- Warmup uses 1s timeouts and is non-blocking for startup success
