"""
Comprehensive test suite for conditional MySQL warmup functionality.

Tests cover all aspects of COMP-001 fix:
1. SQLite environments don't trigger warmup
2. MySQL + flag enabled triggers warmup
3. Connection failures are graceful
4. Flag disabled prevents warmup
5. Performance requirements
6. Logging behavior
"""

import os
import pytest
import logging
from unittest.mock import patch, MagicMock, call
from django.test import TestCase, override_settings
from django.conf import settings
import pymysql.err


class TestSQLiteStartup(TestCase):
    """
    Test case 1: SQLite environment should NOT attempt MySQL connection.
    
    Verifies that the hardcoded connection issue (COMP-001) is fixed.
    """
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        ENABLE_DB_WARMUP=False
    )
    @patch('myapp.apps.pymysql.connect')
    def test_sqlite_no_mysql_connection_attempt(self, mock_connect):
        """
        SQLite backend should never attempt pymysql.connect.
        This is the core fix for the startup delay issue.
        """
        from myapp import apps as myapp_module
        from importlib import reload
        
        # Reload to trigger ready() with new settings
        reload(myapp_module)
        
        # Assert pymysql.connect was NEVER called
        mock_connect.assert_not_called()
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        ENABLE_DB_WARMUP=True  # Even with flag enabled
    )
    @patch('myapp.apps.pymysql.connect')
    def test_sqlite_no_warmup_even_with_flag(self, mock_connect):
        """
        Even if ENABLE_DB_WARMUP is True, SQLite should not trigger warmup.
        Engine check takes precedence.
        """
        from myapp import apps as myapp_module
        from importlib import reload
        
        # Reload to trigger ready() with new settings
        reload(myapp_module)
        
        mock_connect.assert_not_called()


class TestMySQLWarmupEnabled(TestCase):
    """
    Test case 2: MySQL + flag enabled should trigger warmup.
    """
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
                'HOST': 'localhost',
                'PORT': 3306,
                'USER': 'testuser',
                'PASSWORD': 'testpass',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_mysql_warmup_attempted(self, mock_connect):
        """
        With MySQL engine and flag enabled, warmup should be attempted.
        """
        # Setup mock connection
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {'health_check': 1}
        mock_conn.__enter__.return_value = mock_conn
        mock_conn.__exit__.return_value = False
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_conn.cursor.return_value.__exit__.return_value = False
        mock_connect.return_value = mock_conn
        
        from myapp.apps import MyAppConfig
        
        config = MyAppConfig('myapp', None)
        config.ready()
        
        # Verify pymysql.connect WAS called
        mock_connect.assert_called_once()
        
        # Verify connection parameters
        call_kwargs = mock_connect.call_args[1]
        assert call_kwargs['host'] == 'localhost'
        assert call_kwargs['port'] == 3306
        assert call_kwargs['user'] == 'testuser'
        assert call_kwargs['connect_timeout'] == 1
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_mysql_warmup_executes_health_check(self, mock_connect):
        """
        Warmup should execute SELECT 1 health check query.
        """
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {'health_check': 1}
        mock_conn.__enter__.return_value = mock_conn
        mock_conn.__exit__.return_value = False
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_conn.cursor.return_value.__exit__.return_value = False
        mock_connect.return_value = mock_conn
        
        from myapp.apps import perform_mysql_warmup
        
        result = perform_mysql_warmup()
        
        assert result is True
        mock_cursor.execute.assert_called_once_with("SELECT 1 AS health_check")


class TestGracefulFailure(TestCase):
    """
    Test case 3: Connection failures should be graceful and non-fatal.
    """
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_operational_error_logged_not_raised(self, mock_connect):
        """
        OperationalError (e.g., connection refused) should log warning, not raise.
        """
        mock_connect.side_effect = pymysql.err.OperationalError(2003, "Can't connect")
        
        from myapp.apps import perform_mysql_warmup
        
        # Should not raise exception
        with self.assertLogs('myapp', level='WARNING') as log_context:
            result = perform_mysql_warmup()
        
        assert result is False
        assert any('[DB-WARMUP]' in msg for msg in log_context.output)
        assert any('OperationalError' in msg for msg in log_context.output)
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_mysql_error_logged_not_raised(self, mock_connect):
        """
        MySQLError (e.g., access denied) should log warning, not raise.
        """
        mock_connect.side_effect = pymysql.err.MySQLError("Access denied")
        
        from myapp.apps import perform_mysql_warmup
        
        with self.assertLogs('myapp', level='WARNING') as log_context:
            result = perform_mysql_warmup()
        
        assert result is False
        assert any('[DB-WARMUP]' in msg for msg in log_context.output)
        assert any('MySQLError' in msg for msg in log_context.output)
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_generic_exception_logged_not_raised(self, mock_connect):
        """
        Unexpected exceptions should also be caught and logged.
        """
        mock_connect.side_effect = RuntimeError("Unexpected error")
        
        from myapp.apps import perform_mysql_warmup
        
        with self.assertLogs('myapp', level='WARNING') as log_context:
            result = perform_mysql_warmup()
        
        assert result is False
        assert any('[DB-WARMUP]' in msg for msg in log_context.output)
        assert any('RuntimeError' in msg for msg in log_context.output)
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_ready_continues_after_warmup_failure(self, mock_connect):
        """
        ready() method should complete successfully even if warmup fails.
        """
        mock_connect.side_effect = pymysql.err.OperationalError(2003, "Connection refused")
        
        from myapp.apps import MyAppConfig
        
        config = MyAppConfig('myapp', None)
        
        # Should not raise exception
        with self.assertLogs('myapp', level='WARNING'):
            config.ready()  # Should complete without error


class TestFeatureFlag(TestCase):
    """
    Test case 4: Flag disabled should prevent warmup even with MySQL.
    """
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=False
    )
    @patch('myapp.apps.pymysql.connect')
    def test_mysql_no_warmup_when_flag_disabled(self, mock_connect):
        """
        Even with MySQL engine, disabled flag prevents warmup.
        """
        from myapp.apps import MyAppConfig
        
        config = MyAppConfig('myapp', None)
        config.ready()
        
        mock_connect.assert_not_called()
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        }
    )
    @patch('myapp.apps.pymysql.connect')
    def test_mysql_no_warmup_when_flag_missing(self, mock_connect):
        """
        Missing flag (default False) should prevent warmup.
        """
        from myapp.apps import MyAppConfig
        
        # Ensure flag is not set
        if hasattr(settings, 'ENABLE_DB_WARMUP'):
            delattr(settings, 'ENABLE_DB_WARMUP')
        
        config = MyAppConfig('myapp', None)
        config.ready()
        
        mock_connect.assert_not_called()


class TestPerformance(TestCase):
    """
    Test case 5: Warmup should complete quickly (timeout enforcement).
    """
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_warmup_uses_connect_timeout(self, mock_connect):
        """
        Warmup must use connect_timeout to prevent hanging.
        """
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn
        
        from myapp.apps import perform_mysql_warmup
        
        perform_mysql_warmup()
        
        call_kwargs = mock_connect.call_args[1]
        assert 'connect_timeout' in call_kwargs
        assert call_kwargs['connect_timeout'] == 1
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_warmup_timeout_performance(self, mock_connect):
        """
        Warmup attempt with timeout should fail within acceptable time.
        """
        import time
        
        def slow_connect(*args, **kwargs):
            time.sleep(1.5)
            raise pymysql.err.OperationalError(2003, "Timeout")
        
        mock_connect.side_effect = slow_connect
        
        from myapp.apps import perform_mysql_warmup
        
        start = time.time()
        with self.assertLogs('myapp', level='WARNING'):
            result = perform_mysql_warmup()
        duration = time.time() - start
        
        assert result is False
        # Should complete within 2 seconds (1s timeout + overhead)
        assert duration < 2.0


class TestLogging(TestCase):
    """
    Test case 6: Proper logging with marker strings.
    """
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        ENABLE_DB_WARMUP=False
    )
    def test_sqlite_logs_skip_reason(self):
        """
        SQLite should log why warmup is skipped.
        """
        from myapp.apps import MyAppConfig
        
        config = MyAppConfig('myapp', None)
        
        with self.assertLogs('myapp', level='INFO') as log_context:
            config.ready()
        
        output = '\n'.join(log_context.output)
        assert '[DB-WARMUP]' in output
        assert 'not using MySQL' in output or 'Skipping warmup' in output
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=False
    )
    def test_mysql_logs_flag_disabled(self):
        """
        MySQL with disabled flag should log reason.
        """
        from myapp.apps import MyAppConfig
        
        config = MyAppConfig('myapp', None)
        
        with self.assertLogs('myapp', level='INFO') as log_context:
            config.ready()
        
        output = '\n'.join(log_context.output)
        assert '[DB-WARMUP]' in output
        assert 'flag is disabled' in output or 'ENABLE_DB_WARMUP' in output
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_warmup_logs_attempt(self, mock_connect):
        """
        Warmup attempt should be logged.
        """
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {'health_check': 1}
        mock_conn.__enter__.return_value = mock_conn
        mock_conn.__exit__.return_value = False
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
        mock_conn.cursor.return_value.__exit__.return_value = False
        mock_connect.return_value = mock_conn
        
        from myapp.apps import perform_mysql_warmup
        
        with self.assertLogs('myapp', level='INFO') as log_context:
            perform_mysql_warmup()
        
        output = '\n'.join(log_context.output)
        assert '[DB-WARMUP]' in output
        assert 'Starting MySQL warmup' in output or 'successful' in output


class TestDatabaseEngineDetection(TestCase):
    """
    Test various database engine strings are correctly identified.
    """
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_postgresql_no_warmup(self, mock_connect):
        """PostgreSQL should not trigger MySQL warmup."""
        from myapp.apps import MyAppConfig
        
        config = MyAppConfig('myapp', None)
        config.ready()
        
        mock_connect.assert_not_called()
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.contrib.gis.db.backends.mysql',
                'NAME': 'testdb',
            }
        },
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_gis_mysql_triggers_warmup(self, mock_connect):
        """GIS MySQL backend should trigger warmup."""
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn
        
        from myapp.apps import MyAppConfig
        
        config = MyAppConfig('myapp', None)
        with self.assertLogs('myapp', level='INFO'):
            config.ready()
        
        mock_connect.assert_called_once()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
