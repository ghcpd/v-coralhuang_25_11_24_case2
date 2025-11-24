# Compatibility Fix: Conditional DB Warmup

Fixes hardcoded MySQL connection that blocks app startup in local/SQLite environments.

## Problem

The original `MyAppConfig.ready()` unconditionally opens a hardcoded PyMySQL connection to `host=1.2.3.4` regardless of the configured database backend. This causes:

- **Local/Test Environments (SQLite)**: Network timeouts or access denied errors that block startup
- **Slow Startup**: Even when MySQL is available, unnecessary connection overhead at initialization
- **Inflexible**: No way to disable warmup without modifying code

### Root Cause

The `apps.py` file ignores Django's `DATABASES` configuration and environment differences:
- No check for the actual database engine (MySQL vs SQLite)
- No feature flag to control warmup behavior
- Failures are fatal (raise exceptions instead of logging warnings)

## Fix Strategy

The refactored `MyAppConfig.ready()` now:

1. **Respects Django Settings**: Reads actual database engine from `DATABASES['default']['ENGINE']`
2. **Conditional Warmup**: Only attempts connection if:
   - The default database engine is MySQL
   - The `ENABLE_DB_WARMUP` feature flag is enabled
3. **Graceful Failure**: Connection failures are logged as warnings, not fatal exceptions
4. **Configurable**: Feature flag via environment variable `ENABLE_DB_WARMUP`

## Before vs After

| Scenario | Before | After |
|----------|--------|-------|
| **SQLite (Local)** | ❌ Fails with network timeout | ✅ Starts instantly |
| **MySQL (Warmup Off)** | ❌ Attempts hardcoded connection | ✅ Skips warmup |
| **MySQL (Warmup On)** | N/A | ✅ Attempts connection with 1s timeout |
| **Connection Failure** | ❌ Crashes startup | ✅ Logs warning, continues |

## Usage

### Quick Start (Linux/macOS)

```bash
# Setup: Install dependencies and apply migrations
bash setup.sh

# Run development server (defaults to port 8000)
bash run.sh

# Run tests
bash test.sh

# Override port
export PORT=8001
bash run.sh
```

### Quick Start (Windows PowerShell)

```powershell
# Setup: Install dependencies and apply migrations
powershell -File setup.ps1

# Run development server (defaults to port 8000)
powershell -File run.ps1

# Run tests
powershell -File test.ps1

# Override port
$env:PORT=8001
powershell -File run.ps1
```

## Feature Flag: Enable Warmup

To enable optional MySQL warmup, set the `ENABLE_DB_WARMUP` environment variable:

### Linux/macOS

```bash
# Enable warmup
export ENABLE_DB_WARMUP=1
python manage.py runserver

# Or in one command
ENABLE_DB_WARMUP=1 python manage.py runserver
```

### Windows PowerShell

```powershell
# Enable warmup
$env:ENABLE_DB_WARMUP=1
python manage.py runserver

# Or reset
$env:ENABLE_DB_WARMUP=$null
```

### Environment Variable Values

The flag recognizes these values as enabled (case-insensitive):
- `1`
- `true`
- `yes`

Any other value (including unset) disables warmup.

## Configuration

### Django Settings

The warmup function reads connection parameters from Django's `DATABASES` configuration:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',  # Must contain 'mysql' to enable warmup
        'HOST': 'localhost',
        'PORT': 3306,
        'USER': 'root',
        'PASSWORD': 'password',
        'NAME': 'mydb',
    }
}
```

### Warmup Timeout

The MySQL connection attempt uses a **1-second timeout** to prevent hanging. This is hardcoded for quick failures.

## Logging & Observability

All warmup events are logged with the `[DB-WARMUP]` prefix:

```
[DB-WARMUP] Starting MySQL connectivity check
[DB-WARMUP] MySQL connectivity check successful (0.12s)
[DB-WARMUP] MySQL connectivity check failed (1.00s): OperationalError: Access denied
[DB-WARMUP] Warmup disabled; skipping
[DB-WARMUP] Default engine is not MySQL; skipping
```

Enable INFO-level logging to see warmup messages:

```python
# In Django settings
LOGGING = {
    'loggers': {
        'myapp': {
            'level': 'INFO',
            'handlers': ['console'],
        },
    },
}
```

## Testing

### Run Tests Locally

```bash
# Linux/macOS
bash test.sh

# Windows PowerShell
powershell -File test.ps1
```

### Test Coverage

The test suite (`tests/test_warmup.py`) covers:

1. **SQLite Startup**: Verifies pymysql is never called with SQLite backend
2. **Flag Control**: Tests warmup only executes when flag is enabled
3. **Engine Check**: Confirms MySQL engine requirement
4. **Graceful Failure**: Connection errors logged but not raised
5. **Settings Integration**: Verifies connection parameters read from Django settings
6. **Flag Variants**: Tests various truthy flag values ('1', 'true', 'yes')

### Example Test Run

```
tests/test_warmup.py::TestWarmupBehavior::test_sqlite_does_not_trigger_pymysql PASSED
tests/test_warmup.py::TestWarmupBehavior::test_warmup_skipped_when_flag_disabled PASSED
tests/test_warmup.py::TestWarmupBehavior::test_warmup_enabled_with_flag PASSED
tests/test_warmup.py::TestWarmupBehavior::test_warmup_graceful_failure_on_connection_error PASSED
tests/test_warmup.py::TestWarmupBehavior::test_warmup_ignores_unexpected_exceptions PASSED
tests/test_warmup.py::TestWarmupBehavior::test_warmup_uses_django_settings PASSED
tests/test_warmup.py::TestWarmupBehavior::test_warmup_with_true_flag_value PASSED
tests/test_warmup.py::TestAppStartup::test_app_ready_with_sqlite_does_not_fail PASSED
tests/test_warmup.py::TestAppStartup::test_app_ready_with_mysql_mocked PASSED
```

## Docker Usage

Build and run the project in a container:

```bash
# Build image
docker build -t db-warmup-fix .

# Run tests in container
docker run --rm db-warmup-fix

# Run server in container (port 8000)
docker run -p 8000:8000 db-warmup-fix python manage.py runserver 0.0.0.0:8000

# Enable warmup in container
docker run -e ENABLE_DB_WARMUP=1 -p 8000:8000 db-warmup-fix python manage.py runserver 0.0.0.0:8000
```

## Project Structure

```
.
├── manage.py                      # Django management script
├── requirements.txt               # Python dependencies
├── Dockerfile                     # Container configuration
├── setup.sh / setup.ps1          # Setup scripts (Bash/PowerShell)
├── run.sh / run.ps1              # Run server scripts
├── test.sh / test.ps1            # Test scripts
├── README.md                      # This file
│
├── myproject/                     # Django project settings
│   ├── __init__.py
│   ├── settings.py               # Main settings (SQLite default)
│   ├── urls.py
│   └── wsgi.py
│
├── myapp/                         # Main application
│   ├── __init__.py
│   ├── apps.py                   # Fixed app config with conditional warmup
│   ├── apps_hardcoded.py         # Original broken version (reference)
│   ├── models.py
│   └── migrations/
│
└── tests/                         # Test suite
    ├── __init__.py
    └── test_warmup.py            # Unit tests for warmup behavior
```

## Key Files

### `myapp/apps.py` (Fixed Version)

Contains the refactored `MyAppConfig` with:
- `perform_mysql_warmup()` function: Handles optional warmup logic
- Conditional checks for database engine and feature flag
- Graceful error handling with logging
- Connection timeout protection (1 second)

### `myapp/apps_hardcoded.py` (Original Broken Version)

Preserved for reference showing the original problem.

### `tests/test_warmup.py`

Comprehensive test suite with 9+ test cases covering all warmup scenarios.

## Troubleshooting

### Tests Fail with "Import Error"

Ensure dependencies are installed:

```bash
# Linux/macOS
bash setup.sh

# Windows
powershell -File setup.ps1
```

### Port Already in Use

Change the port:

```bash
# Linux/macOS
export PORT=8001
bash run.sh

# Windows
$env:PORT=8001
powershell -File run.ps1
```

### MySQL Connection Fails Even with Flag Enabled

Check:
1. MySQL server is running and accessible
2. Connection parameters in `myproject/settings.py` are correct
3. User credentials have appropriate permissions
4. Network connectivity to the host

Warmup will log the specific error; check Django logs at INFO level.

## Implementation Details

### Warmup Function Flow

```
perform_mysql_warmup()
  ├─ Check PyMySQL installed
  ├─ Check ENABLE_DB_WARMUP flag
  ├─ Check default engine contains 'mysql'
  ├─ Read connection parameters from Django settings
  └─ Attempt connection with 1s timeout
       ├─ Success → Log info, return True
       ├─ PyMySQL error → Log warning, return False
       └─ Other error → Log warning, return False
```

### App Ready Hook

`MyAppConfig.ready()` is called by Django during initialization:
1. Logs "MyApp is ready"
2. Calls `perform_mysql_warmup()`
3. Returns normally (never raises)

## Non-Goals

- Full MySQL integration testing
- Advanced retry/backoff mechanisms
- External configuration management (e.g., external config files)
- Health endpoints or metrics

## Optional Enhancements

Potential future improvements:
- Metrics counter for warmup attempts
- Environment-based selective logging
- Health check endpoint
- Configurable timeout via settings/env

## Related Files

- **Original Problem**: `myapp/apps_hardcoded.py`
- **Fixed Implementation**: `myapp/apps.py`
- **Feature Flag**: Environment variable `ENABLE_DB_WARMUP`
- **Django Settings**: `myproject/settings.py`

## Support

For issues or questions:
1. Check Django and PyMySQL logs at INFO level
2. Review test cases in `tests/test_warmup.py`
3. Verify `DATABASES` configuration in `myproject/settings.py`
4. Ensure `ENABLE_DB_WARMUP` is properly set if using warmup

---

**Version**: 1.0  
**Last Updated**: November 2024  
**Status**: Production Ready
