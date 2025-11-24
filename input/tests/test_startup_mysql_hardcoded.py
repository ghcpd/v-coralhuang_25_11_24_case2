import os
import sys
import types
import time
import pytest

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'test_settings')

import django  # noqa: E402
from django.conf import settings


def setup_function():
    # Ensure settings object is usable for tests and reset relevant entries
    settings.ENABLE_DB_WARMUP = False
    settings.DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': ':memory:',
        }
    }
    # Ensure a shim pymysql module exists so tests can monkeypatch its attributes safely
    mod = types.ModuleType('pymysql')
    mod.MySQLError = type('MySQLError', (Exception,), {})
    def _dummy(*a, **k):
        raise AssertionError('pymysql.connect should not be called in default tests')
    mod.connect = _dummy
    # Provide a cursors namespace with a DictCursor object for code that references it
    mod.cursors = types.SimpleNamespace(DictCursor=object)
    sys.modules.setdefault('pymysql', mod)


def test_sqlite_startup_does_not_attempt_pymysql_connect(monkeypatch):
    """When default engine is SQLite, ready() should skip any PyMySQL connect attempt."""
    # Patch pymysql.connect so that any accidental call fails loudly
    monkeypatch.setattr('pymysql.connect', lambda *a, **k: (_ for _ in ()).throw(AssertionError('pymysql.connect should not be called')), raising=False)

    # Import app config and call ready() directly (avoid django.setup side-effects)
    from myapp.apps import MyAppConfig

    # Should not raise — construct AppConfig with app name and module object
    from myapp.apps import MyAppConfig
    import importlib
    mod = importlib.import_module('myapp')
    MyAppConfig('myapp', mod).ready()


def test_mysql_engine_with_flag_attempts_warmup(monkeypatch):
    """When engine looks like MySQL and flag is enabled we should attempt a connect."""
    called = {}

    def fake_connect(*a, **k):
        called['yes'] = True
        class Dummy:
            def cursor(self):
                class C:
                    def __enter__(self):
                        return self
                    def __exit__(self, exc_type, exc, tb):
                        return False
                    def execute(self, *a, **k):
                        return 1
                return C()
        return Dummy()

    monkeypatch.setattr('pymysql.connect', fake_connect, raising=False)

    settings.DATABASES['default']['ENGINE'] = 'django.db.backends.mysql'
    settings.ENABLE_DB_WARMUP = True

    from myapp.apps import MyAppConfig
    import importlib
    mod = importlib.import_module('myapp')
    MyAppConfig('myapp', mod).ready()

    assert called.get('yes', False) is True


def test_warmup_failure_logs_warning_and_does_not_raise(monkeypatch, caplog):
    """If the warmup attempt fails it should log a warning and not raise an error."""
    def raising_connect(*a, **k):
        # raise a PyMySQL-style error class so the code's MySQLError handling triggers
        raise pymysql.MySQLError('simulated failure')

    # ensure there's a pymysql module with a MySQLError type in sys.modules
    pymysql = types.ModuleType('pymysql')
    pymysql.MySQLError = type('MySQLError', (Exception,), {})
    # create a cursors namespace with a DictCursor symbol expected by the code
    pymysql.cursors = types.SimpleNamespace(DictCursor=object)
    pymysql.connect = raising_connect
    monkeypatch.setitem(sys.modules, 'pymysql', pymysql)

    settings.DATABASES['default']['ENGINE'] = 'django.db.backends.mysql'
    settings.ENABLE_DB_WARMUP = True

    from myapp.apps import MyAppConfig

    import importlib
    mod = importlib.import_module('myapp')

    start = time.monotonic()
    MyAppConfig('myapp', mod).ready()
    duration = time.monotonic() - start

    assert duration < 2.0, 'warmup should not block startup for long'
    assert any('[DB-WARMUP]' in rec.getMessage() for rec in caplog.records)


def test_mysql_engine_but_flag_disabled_does_not_attempt(monkeypatch):
    """If engine is MySQL but the flag is disabled, warmup should be skipped."""

    # Replace connect with an assertion-raising spy
    monkeypatch.setattr('pymysql.connect', lambda *a, **k: (_ for _ in ()).throw(AssertionError('should not connect')), raising=False)

    settings.DATABASES['default']['ENGINE'] = 'django.db.backends.mysql'
    settings.ENABLE_DB_WARMUP = False

    import importlib
    mod = importlib.import_module('myapp')
    from myapp.apps import MyAppConfig
    # Should not raise because connect isn't called
    MyAppConfig('myapp', mod).ready()
