# Compatibility Fix: Conditional DB Warmup

This project demonstrates a compatibility fix for an application that previously performed a hardcoded MySQL connection at application startup.

## Problem

The original `myapp.apps.MyAppConfig.ready()` unconditionally opened a hardcoded PyMySQL connection (host `1.2.3.4`, etc.), which could fail or block startup when running locally or in tests where SQLite is used.

## Root cause

The code ignored Django `DATABASES` configuration and unconditionally attempted to open a remote MySQL connection during app initialization.

## Fix strategy

- Preserve the original, failing implementation for reference at `myapp/apps_hardcoded.py`.
- Replace `myapp/apps.py` with a conditional warmup:
  - Only runs when the default database engine contains `mysql` and the feature flag `ENABLE_DB_WARMUP` is enabled (boolean setting or environment variable `ENABLE_DB_WARMUP=1`).
  - Performs a lightweight connect with a short `connect_timeout=1` and logs successes or warnings. Failures are non-fatal.

## Feature flag

Enable the warmup using environment variable or Django setting:

```bash
export ENABLE_DB_WARMUP=1
```

Or set `ENABLE_DB_WARMUP = True` in your settings module.

## Scripts
  
  - Bash:
    - `./scripts/setup.sh` — install deps and apply migrations
    - `./scripts/run.sh` — start dev server (idempotent on port)
    - `./scripts/test.sh` — run tests and simulate warmup
  - PowerShell:
    - `.\scripts\setup.ps1`, `run.ps1`, `test.ps1`

Example Docker commands:

```bash
docker build -t warmup-fix .
docker run --rm warmup-fix
```

## Tests

Tests assert the following:

1. Default SQLite startup does NOT call `pymysql.connect`.
2. When DB engine looks like MySQL and `ENABLE_DB_WARMUP` is enabled, warmup is attempted.
3. Warmup failure logs a warning and does not raise.

Run tests with pytest (after installing dependencies):

```bash
./scripts/setup.sh
./scripts/test.sh
```
