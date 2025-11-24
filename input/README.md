# Compatibility Fix: Conditional DB Warmup

## Problem
MyApp previously attempted an unconditional PyMySQL connection during `AppConfig.ready()`, causing local and test environments (using SQLite) to fail or hang due to hardcoded remote MySQL settings.

## Root Cause
The `ready()` method ignored Django's `DATABASES` setting and unconditionally connected to a remote MySQL server.

## Fix Strategy
- Preserve original hardcoded behavior in `myapp/apps_hardcoded.py` for reference.
- Implement a safe `perform_mysql_warmup(...)` that only runs when `DATABASES['default']['ENGINE']` contains `mysql` and either `settings.ENABLE_DB_WARMUP` or `ENABLE_DB_WARMUP=1` environment variable is set.
- Warmup uses a short connect timeout (1 second) and logs warnings on failure instead of raising errors.

## Usage
Enable warmup with an environment variable or setting:

```
export ENABLE_DB_WARMUP=1
python manage.py runserver
```

By default, with `DATABASES` set to SQLite or without the flag, no warmup will be attempted.

## Scripts
- `setup.sh` / `setup.ps1`: Install requirements and run migrations
- `run.sh` / `run.ps1`: Start the Django dev server on configurable PORT
- `test.sh` / `test.ps1`: Run unit tests; includes a warmup-enabled run to test behavior

## Docker
Build and run container with:
```
docker build -t warmup-fix .
docker run --rm warmup-fix
```

## Testing
Run the test suite locally using pytest:
```
bash setup.sh
bash test.sh
```

## Before vs After
| Scenario | Before | After |
|---|---|---|
| SQLite tests | Startup failed or blocked due to hardcoded MySQL | Startup completes without remote connection attempt |
| MySQL configured + flag | Attempted connection to remote DB without guard | Optional warmup attempted (fast) with non-fatal warnings on failure |
