import importlib
import os
import sys

# Ensure the 'input' module root is on the import path for test runs
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import pytest


def _reload_apps_module():
    # Ensure we reload the app to pick up any monkeypatches or env changes
    importlib.invalidate_caches()
    try:
        return importlib.reload(importlib.import_module('myapp.apps'))
    except Exception:
        # If the import itself fails, that's fine for some tests
        return None


def test_startup_sqlite_does_not_warmup(monkeypatch):
    """Django start with SQLite should not call warmup."""
    apps_mod = importlib.import_module('myapp.apps')
    called = {'value': False}

    def fake_warmup(settings):
        called['value'] = True

    monkeypatch.setattr(apps_mod, 'perform_mysql_warmup', fake_warmup, raising=True)
    fake_settings = type('S', (), {})()
    fake_settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3'}}
    fake_settings.ENABLE_DB_WARMUP = False
    monkeypatch.setattr(apps_mod, 'settings', fake_settings, raising=False)
    # Construct app config and call ready directly
    cfg = apps_mod.MyAppConfig('myapp', apps_mod)
    cfg.ready()
    assert called['value'] is False


def test_startup_mysql_with_flag_attempts_warmup(monkeypatch, caplog):
    """With MySQL engine + flag, warmup should be attempted and logged."""
    apps_mod = importlib.import_module('myapp.apps')

    called = {'value': False}

    def fake_warmup(settings):
        called['value'] = True

    monkeypatch.setattr(apps_mod, 'perform_mysql_warmup', fake_warmup, raising=True)
    fake_settings = type('S', (), {})()
    fake_settings.DATABASES = {
        'default': {'ENGINE': 'django.db.backends.mysql', 'HOST': '1.2.3.4', 'PORT': '3306'}
    }
    fake_settings.ENABLE_DB_WARMUP = False
    # Apply fake settings into the module directly (no reload)
    monkeypatch.setattr(apps_mod, 'settings', fake_settings, raising=False)
    monkeypatch.setenv('ENABLE_DB_WARMUP', '1')
    import logging
    caplog.set_level(logging.INFO)
    caplog.clear()
    cfg = apps_mod.MyAppConfig('myapp', apps_mod)
    cfg.ready()
    assert called['value'] is True


def test_warmup_failure_is_logged_and_ignored(monkeypatch, caplog):
    """If pymysql.connect raises a MySQLError, it should be logged and not raised."""
    apps_mod = importlib.import_module('myapp.apps')

    # Ensure a dummy pymysql that raises on connect
    class DummyErr(Exception):
        pass

    class DummyPymysql:
        class err:
            class MySQLError(Exception):
                pass

        class cursors:
            class DictCursor:
                pass

        @staticmethod
        def connect(**kwargs):
            raise DummyPymysql.err.MySQLError('simulated failure')

    # Create a dummy `pymysql` module and a pymysql.err module for the import
    import sys
    import types
    pymod = types.ModuleType('pymysql')
    errmod = types.ModuleType('pymysql.err')
    setattr(errmod, 'MySQLError', DummyPymysql.err.MySQLError)
    pymod.err = errmod
    pymod.cursors = types.SimpleNamespace(DictCursor=DummyPymysql.cursors.DictCursor)
    def connect(**kwargs):
        return DummyPymysql.connect(**kwargs)
    pymod.connect = connect
    sys.modules['pymysql'] = pymod
    sys.modules['pymysql.err'] = errmod
    fake_settings = type('S', (), {})()
    fake_settings.DATABASES = {
        'default': {'ENGINE': 'django.db.backends.mysql', 'HOST': '1.2.3.4', 'PORT': '3306'}
    }
    fake_settings.ENABLE_DB_WARMUP = False
    monkeypatch.setattr(apps_mod, 'settings', fake_settings, raising=False)
    monkeypatch.setenv('ENABLE_DB_WARMUP', '1')
    import logging
    caplog.set_level(logging.WARNING)
    caplog.clear()
    cfg = apps_mod.MyAppConfig('myapp', apps_mod)
    cfg.ready()
    assert any('[DB-WARMUP] Warmup failed' in r.message for r in caplog.records)


def test_flag_disabled_with_mysql_does_not_attempt(monkeypatch):
    """If the flag is disabled, even with MySQL engine, warmup should not be called."""
    apps_mod = importlib.import_module('myapp.apps')
    called = {'value': False}

    def fake_warmup(settings):
        called['value'] = True

    monkeypatch.setattr(apps_mod, 'perform_mysql_warmup', fake_warmup, raising=True)
    fake_settings = type('S', (), {})()
    fake_settings.DATABASES = {
        'default': {'ENGINE': 'django.db.backends.mysql', 'HOST': '1.2.3.4', 'PORT': '3306'}
    }
    fake_settings.ENABLE_DB_WARMUP = False
    monkeypatch.setattr(apps_mod, 'settings', fake_settings, raising=False)
    monkeypatch.setenv('ENABLE_DB_WARMUP', '0')
    # Do not reload the module; apply settings in-place
    cfg = apps_mod.MyAppConfig('myapp', apps_mod)
    cfg.ready()
    assert not called['value']


def test_warmup_uses_connect_timeout(monkeypatch):
    """Ensure connect_timeout is passed to PyMySQL connect call (and short)."""
    apps_mod = importlib.import_module('myapp.apps')
    import types
    import sys

    called = {}

    def connect(**kwargs):
        called.update(kwargs)
        raise Exception('stop')

    pymod = types.ModuleType('pymysql')
    errmod = types.ModuleType('pymysql.err')
    setattr(errmod, 'MySQLError', Exception)
    pymod.err = errmod
    pymod.cursors = types.SimpleNamespace(DictCursor=object)
    pymod.connect = connect
    sys.modules['pymysql'] = pymod
    sys.modules['pymysql.err'] = errmod

    fake_settings = type('S', (), {})()
    fake_settings.DATABASES = {
        'default': {'ENGINE': 'django.db.backends.mysql', 'HOST': '1.2.3.4', 'PORT': '3306'}
    }
    fake_settings.ENABLE_DB_WARMUP = False
    monkeypatch.setattr(apps_mod, 'settings', fake_settings, raising=False)
    monkeypatch.setenv('ENABLE_DB_WARMUP', '1')

    cfg = apps_mod.MyAppConfig('myapp', apps_mod)
    try:
        cfg.ready()
    except Exception:
        # connect raises an Exception to stop the flow; ignore
        pass
    assert 'connect_timeout' in called and int(called['connect_timeout']) <= 1

