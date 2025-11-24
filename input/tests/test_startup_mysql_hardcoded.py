import os
import logging
import importlib

import pytest

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'test_settings')

from django.conf import settings


def _configure_if_needed():
    if not settings.configured:
        settings.configure(
            SECRET_KEY='test',
            DEBUG=True,
            INSTALLED_APPS=['myapp.apps.MyAppConfig'],
            DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}},
        )


def test_sqlite_startup_skips_warmup(monkeypatch, caplog):
    _configure_if_needed()
    # Ensure we run with SQLite engine and no flag set
    settings.DATABASES['default'] = {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}
    os.environ.pop('ENABLE_DB_WARMUP', None)

    # Prevent pymysql from being called at all
    def connect_should_not_be_called(*args, **kwargs):
        raise AssertionError('pymysql.connect should not be called when using SQLite')

    import sys, types
    fake = types.SimpleNamespace(connect=connect_should_not_be_called)
    monkeypatch.setitem(sys.modules, 'pymysql', fake)

    caplog.set_level(logging.INFO)

    # Call ready directly
    import importlib
    from myapp.apps import MyAppConfig
    module = importlib.import_module('myapp')
    MyAppConfig('myapp', module).ready()

    # No connect was attempted (monkeypatch would raise if called) and
    # a skip log is allowed.
    assert any('DB engine is not MySQL' in rec.getMessage() for rec in caplog.records)


def test_mysql_with_flag_attempt_logs_and_does_not_raise(monkeypatch, caplog):
    _configure_if_needed()
    # Set DB engine to MySQL and enable warmup via env var
    settings.DATABASES['default'] = {'ENGINE': 'django.db.backends.mysql', 'NAME': 'db', 'HOST': '1.2.3.4', 'PORT': '3306'}
    os.environ['ENABLE_DB_WARMUP'] = '1'

    called = {'count': 0}

    import sys, types

    def fake_connect(*args, **kwargs):
        called['count'] += 1
        raise OSError('simulated network failure')

    fake = types.SimpleNamespace(connect=fake_connect)
    monkeypatch.setitem(sys.modules, 'pymysql', fake)

    caplog.set_level(logging.WARNING)

    import importlib
    from myapp.apps import MyAppConfig

    module = importlib.import_module('myapp')
    # Should not raise even if connect fails
    MyAppConfig('myapp', module).ready()

    assert called['count'] == 1
    assert any('[DB-WARMUP]' in rec.getMessage() for rec in caplog.records)


def test_mysql_flag_disabled_no_attempt(monkeypatch, caplog):
    _configure_if_needed()
    settings.DATABASES['default'] = {'ENGINE': 'django.db.backends.mysql', 'NAME': 'db'}
    os.environ.pop('ENABLE_DB_WARMUP', None)

    import sys, types

    def connect_should_not_be_called(*args, **kwargs):
        raise AssertionError('pymysql.connect should not be called when flag disabled')

    fake = types.SimpleNamespace(connect=connect_should_not_be_called)
    monkeypatch.setitem(sys.modules, 'pymysql', fake)

    caplog.set_level(logging.INFO)

    import importlib
    from myapp.apps import MyAppConfig

    module = importlib.import_module('myapp')
    MyAppConfig('myapp', module).ready()

    # No connect attempted and a warmup-disabled log is expected
    assert any('Warmup disabled by feature flag' in rec.getMessage() for rec in caplog.records)
