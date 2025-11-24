import types
import logging
import time
import importlib

import pytest

import myapp.apps as apps


# Helper to create a lightweight settings stub

def make_settings(engine='django.db.backends.sqlite3', flag=False, **kwargs):
    s = types.SimpleNamespace()
    s.ENABLE_DB_WARMUP = flag
    db = {
        'ENGINE': engine,
        'NAME': kwargs.get('NAME', ':memory:'),
        'USER': kwargs.get('USER', ''),
        'PASSWORD': kwargs.get('PASSWORD', ''),
        'HOST': kwargs.get('HOST', ''),
        'PORT': kwargs.get('PORT', ''),
        'OPTIONS': kwargs.get('OPTIONS', {}),
    }
    s.DATABASES = {'default': db}
    return s


@pytest.fixture(autouse=True)
def reset_warmup(monkeypatch):
    # Ensure warmup can run fresh each test
    monkeypatch.setattr(apps, '_warmup_done', False, raising=False)
    monkeypatch.delenv('ENABLE_DB_WARMUP', raising=False)


def test_sqlite_startup_skips_warmup(monkeypatch):
    fake_settings = make_settings(engine='django.db.backends.sqlite3', flag=True)
    called = False

    def fake_connect(*args, **kwargs):
        nonlocal called
        called = True

    monkeypatch.setattr(apps, 'settings', fake_settings)
    monkeypatch.setattr(apps.pymysql, 'connect', fake_connect)

    attempted = apps.perform_mysql_warmup()
    assert attempted is False
    assert called is False


def test_mysql_with_flag_attempts_warmup(monkeypatch):
    fake_settings = make_settings(
        engine='django.db.backends.mysql', flag=True, HOST='localhost', PORT='3306', USER='u', PASSWORD='p', NAME='d'
    )
    called_kwargs = {}

    class DummyCursor:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def execute(self, sql):
            return 1

    class DummyConn:
        def cursor(self):
            return DummyCursor()

        def close(self):
            pass

    def fake_connect(**kwargs):
        called_kwargs.update(kwargs)
        return DummyConn()

    monkeypatch.setattr(apps, 'settings', fake_settings)
    monkeypatch.setattr(apps.pymysql, 'connect', fake_connect)

    attempted = apps.perform_mysql_warmup()
    assert attempted is True
    assert called_kwargs.get('connect_timeout') == 1
    assert called_kwargs.get('host') == 'localhost'


def test_mysql_flag_disabled_does_not_attempt(monkeypatch):
    fake_settings = make_settings(engine='django.db.backends.mysql', flag=False)
    called = False

    def fake_connect(**kwargs):
        nonlocal called
        called = True

    monkeypatch.setattr(apps, 'settings', fake_settings)
    monkeypatch.setattr(apps.pymysql, 'connect', fake_connect)

    attempted = apps.perform_mysql_warmup()
    assert attempted is False
    assert called is False


def test_warmup_failure_logs_warning(monkeypatch, caplog):
    fake_settings = make_settings(engine='django.db.backends.mysql', flag=True)

    def fake_connect(**kwargs):
        raise apps.pymysql.MySQLError("boom")

    monkeypatch.setattr(apps, 'settings', fake_settings)
    monkeypatch.setattr(apps.pymysql, 'connect', fake_connect)

    with caplog.at_level(logging.WARNING):
        attempted = apps.perform_mysql_warmup()
    assert attempted is True
    assert any('[DB-WARMUP] Warmup failed' in rec.message for rec in caplog.records)


def test_warmup_env_flag_overrides_setting(monkeypatch):
    # Setting says False but env enables
    fake_settings = make_settings(engine='django.db.backends.mysql', flag=False)
    monkeypatch.setenv('ENABLE_DB_WARMUP', '1')
    called = False

    class DummyConn:
        def cursor(self):
            class DummyCursor:
                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def execute(self, sql):
                    return 1

            return DummyCursor()

        def close(self):
            pass

    def fake_connect(**kwargs):
        nonlocal called
        called = True
        return DummyConn()

    monkeypatch.setattr(apps, 'settings', fake_settings)
    monkeypatch.setattr(apps.pymysql, 'connect', fake_connect)

    attempted = apps.perform_mysql_warmup()
    assert attempted is True
    assert called is True


def test_warmup_marker_in_logs(monkeypatch, caplog):
    fake_settings = make_settings(engine='django.db.backends.mysql', flag=True)

    class DummyConn:
        def cursor(self):
            class DummyCursor:
                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def execute(self, sql):
                    return 1

            return DummyCursor()

        def close(self):
            pass

    def fake_connect(**kwargs):
        return DummyConn()

    monkeypatch.setattr(apps, 'settings', fake_settings)
    monkeypatch.setattr(apps.pymysql, 'connect', fake_connect)

    with caplog.at_level(logging.INFO):
        apps.perform_mysql_warmup()
    assert any('[DB-WARMUP]' in rec.message for rec in caplog.records)


def test_ready_uses_perform_mysql_warmup(monkeypatch):
    fake_settings = make_settings(engine='django.db.backends.sqlite3', flag=True)
    called = False

    def fake_warmup():
        nonlocal called
        called = True

    config = apps.MyAppConfig('myapp', importlib.import_module('myapp'))
    monkeypatch.setattr(apps, 'perform_mysql_warmup', fake_warmup)
    monkeypatch.setattr(apps, 'settings', fake_settings)

    config.ready()
    assert called is True


def test_warmup_guard_prevents_repeated_calls(monkeypatch):
    fake_settings = make_settings(engine='django.db.backends.mysql', flag=True)
    call_count = 0

    class DummyConn:
        def cursor(self):
            class DummyCursor:
                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def execute(self, sql):
                    return 1

            return DummyCursor()

        def close(self):
            pass

    def fake_connect(**kwargs):
        nonlocal call_count
        call_count += 1
        return DummyConn()

    monkeypatch.setattr(apps, 'settings', fake_settings)
    monkeypatch.setattr(apps.pymysql, 'connect', fake_connect)

    apps.perform_mysql_warmup()
    apps.perform_mysql_warmup()

    assert call_count == 1
