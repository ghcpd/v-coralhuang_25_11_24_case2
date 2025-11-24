"""
Unit tests for myapp with focus on conditional MySQL warmup behavior.

Tests verify:
1. SQLite startup does not attempt pymysql connection
2. Warmup only executes when engine is MySQL AND flag is enabled
3. Connection failures are graceful (logged, not raised)
4. Warmup can be toggled via environment variable
"""
import os
from unittest import mock

import pytest
from django.conf import settings

from myapp.apps import perform_mysql_warmup


class TestWarmupBehavior(object):
    """Test conditional MySQL warmup behavior."""

    def test_sqlite_does_not_trigger_pymysql(self):
        """
        Test: SQLite backend does not attempt pymysql connection.
        
        When using SQLite (default settings), perform_mysql_warmup should
        return False and never call pymysql.connect.
        """
        # Verify default settings use SQLite
        engine = settings.DATABASES['default']['ENGINE']
        assert 'sqlite' in engine.lower()
        
        # Mock pymysql to detect any call attempt
        with mock.patch('pymysql.connect') as mock_connect:
            # Ensure warmup is disabled (default)
            if 'ENABLE_DB_WARMUP' in os.environ:
                del os.environ['ENABLE_DB_WARMUP']
            
            result = perform_mysql_warmup()
            
            # Should return False and never call pymysql.connect
            assert result is False
            mock_connect.assert_not_called()

    def test_warmup_skipped_when_flag_disabled(self):
        """
        Test: Warmup is skipped when ENABLE_DB_WARMUP is not set.
        
        Even if we could connect to MySQL, without the flag enabled
        we should skip warmup entirely.
        """
        # Ensure flag is not set
        if 'ENABLE_DB_WARMUP' in os.environ:
            del os.environ['ENABLE_DB_WARMUP']
        
        with mock.patch('pymysql.connect') as mock_connect:
            result = perform_mysql_warmup()
            
            # Should skip before even trying to connect
            assert result is False
            mock_connect.assert_not_called()

    def test_warmup_enabled_with_flag(self):
        """
        Test: Warmup executes when flag is enabled and engine is MySQL.
        
        Set ENABLE_DB_WARMUP=1 and mock the database to MySQL,
        verify warmup attempts connection.
        """
        with mock.patch.dict(os.environ, {'ENABLE_DB_WARMUP': '1'}):
            with mock.patch.dict(settings.DATABASES, {
                'default': {
                    'ENGINE': 'django.db.backends.mysql',
                    'HOST': 'testhost',
                    'PORT': 3306,
                    'USER': 'testuser',
                    'PASSWORD': 'testpass',
                    'NAME': 'testdb',
                }
            }):
                with mock.patch('pymysql.connect') as mock_connect:
                    # Mock successful connection
                    mock_conn = mock.MagicMock()
                    mock_connect.return_value = mock_conn
                    
                    result = perform_mysql_warmup()
                    
                    # Should attempt connection
                    assert result is True
                    mock_connect.assert_called_once()
                    mock_conn.close.assert_called_once()

    def test_warmup_graceful_failure_on_connection_error(self):
        """
        Test: Connection failure during warmup logs warning but does not raise.
        
        Simulate pymysql connection failure and verify it's handled gracefully.
        """
        with mock.patch.dict(os.environ, {'ENABLE_DB_WARMUP': '1'}):
            with mock.patch.dict(settings.DATABASES, {
                'default': {
                    'ENGINE': 'django.db.backends.mysql',
                    'HOST': 'nonexistent.host',
                    'PORT': 3306,
                    'USER': 'baduser',
                    'PASSWORD': 'badpass',
                    'NAME': 'testdb',
                }
            }):
                with mock.patch('pymysql.connect') as mock_connect:
                    # Simulate connection error
                    import pymysql
                    mock_connect.side_effect = pymysql.OperationalError(
                        1045, "Access denied for user 'baduser'"
                    )
                    
                    # Should not raise, only log and return False
                    result = perform_mysql_warmup()
                    
                    assert result is False
                    mock_connect.assert_called_once()

    def test_warmup_ignores_unexpected_exceptions(self):
        """
        Test: Unexpected exceptions during warmup are caught and logged.
        
        Verify graceful handling of non-PyMySQL exceptions.
        """
        with mock.patch.dict(os.environ, {'ENABLE_DB_WARMUP': '1'}):
            with mock.patch.dict(settings.DATABASES, {
                'default': {
                    'ENGINE': 'django.db.backends.mysql',
                    'HOST': 'localhost',
                    'PORT': 3306,
                    'USER': 'user',
                    'PASSWORD': 'pass',
                    'NAME': 'db',
                }
            }):
                with mock.patch('pymysql.connect') as mock_connect:
                    # Simulate unexpected error
                    mock_connect.side_effect = RuntimeError("Unexpected error")
                    
                    # Should not raise
                    result = perform_mysql_warmup()
                    
                    assert result is False

    def test_warmup_uses_django_settings(self):
        """
        Test: Warmup uses connection parameters from Django settings.
        
        Verify that warmup reads HOST, PORT, USER, PASSWORD, NAME from
        DATABASES configuration.
        """
        with mock.patch.dict(os.environ, {'ENABLE_DB_WARMUP': '1'}):
            custom_settings = {
                'default': {
                    'ENGINE': 'django.db.backends.mysql',
                    'HOST': 'custom.mysql.host',
                    'PORT': 3307,
                    'USER': 'custom_user',
                    'PASSWORD': 'custom_pass',
                    'NAME': 'custom_db',
                }
            }
            with mock.patch.dict(settings.DATABASES, custom_settings):
                with mock.patch('pymysql.connect') as mock_connect:
                    mock_conn = mock.MagicMock()
                    mock_connect.return_value = mock_conn
                    
                    perform_mysql_warmup()
                    
                    # Verify connection was attempted with correct parameters
                    call_kwargs = mock_connect.call_args[1]
                    assert call_kwargs['host'] == 'custom.mysql.host'
                    assert call_kwargs['port'] == 3307
                    assert call_kwargs['user'] == 'custom_user'
                    assert call_kwargs['password'] == 'custom_pass'
                    assert call_kwargs['database'] == 'custom_db'

    def test_warmup_with_true_flag_value(self):
        """
        Test: Warmup recognizes various truthy flag values.
        
        Verify that ENABLE_DB_WARMUP='true', 'yes', and '1' all work.
        """
        for flag_value in ['1', 'true', 'True', 'yes', 'Yes']:
            with mock.patch.dict(os.environ, {'ENABLE_DB_WARMUP': flag_value}):
                with mock.patch.dict(settings.DATABASES, {
                    'default': {
                        'ENGINE': 'django.db.backends.mysql',
                        'HOST': 'localhost',
                        'PORT': 3306,
                        'USER': 'root',
                        'PASSWORD': '',
                        'NAME': 'mysql',
                    }
                }):
                    with mock.patch('pymysql.connect') as mock_connect:
                        mock_conn = mock.MagicMock()
                        mock_connect.return_value = mock_conn
                        
                        result = perform_mysql_warmup()
                        
                        # All truthy values should trigger warmup attempt
                        if flag_value.lower() in ('1', 'true', 'yes'):
                            assert result is True
                            mock_connect.assert_called_once()


class TestAppStartup(object):
    """Test that app startup respects settings."""

    def test_app_ready_with_sqlite_does_not_fail(self):
        """
        Test: App startup with SQLite settings does not fail.

        The MyAppConfig.ready() method should complete without errors
        when using SQLite backend.
        """
        from myapp.apps import MyAppConfig, perform_mysql_warmup
        
        # Directly test the perform_mysql_warmup function
        # which is called by ready()
        with mock.patch('pymysql.connect') as mock_connect:
            # Should not raise any exception
            try:
                result = perform_mysql_warmup()
                # Should skip due to SQLite engine
                assert result is False
                mock_connect.assert_not_called()
            except Exception as e:
                pytest.fail(f"Warmup failed with SQLite: {e}")

    def test_app_ready_with_mysql_mocked(self):
        """
        Test: App startup with MySQL backend handles warmup gracefully.

        Even with MySQL engine, if warmup is disabled, startup should
        complete without errors.
        """
        # Ensure warmup flag is off
        if 'ENABLE_DB_WARMUP' in os.environ:
            del os.environ['ENABLE_DB_WARMUP']

        # Temporarily mock settings
        with mock.patch.dict(settings.DATABASES, {
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'HOST': 'localhost',
                'PORT': 3306,
                'USER': 'root',
                'PASSWORD': '',
                'NAME': 'mysql',
            }
        }):
            with mock.patch('pymysql.connect') as mock_connect:
                # Should not attempt connection (flag disabled)
                try:
                    result = perform_mysql_warmup()
                    assert result is False
                    mock_connect.assert_not_called()
                except Exception as e:
                    pytest.fail(f"Warmup failed: {e}")



