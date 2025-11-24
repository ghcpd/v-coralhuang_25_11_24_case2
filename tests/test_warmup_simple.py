"""
Simplified comprehensive test suite for conditional MySQL warmup functionality.

Tests verify the COMP-001 fix using direct function calls and settings overrides.
"""

import logging
from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings
import pymysql.err


class TestSQLiteStartup(TestCase):
    """
    Test case 1: SQLite environment should NOT attempt MySQL connection.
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
    @patch('myapp.apps.logger')
    def test_sqlite_skips_warmup(self, mock_logger, mock_connect):
        """SQLite backend should skip warmup check entirely."""
        from myapp.apps import MyAppConfig
        from django.conf import settings
        
        # Create config and call ready
        config = MyAppConfig.create('myapp')
        config.ready()
        
        # Verify pymysql.connect was NOT called
        mock_connect.assert_not_called()
        
        # Verify logging indicated skip
        assert any(
            '[DB-WARMUP]' in str(call) and 'Skipping' in str(call)
            for call in mock_logger.info.call_args_list
        )


class TestMySQLWarmup(TestCase):
    """Test MySQL warmup when enabled."""
    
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
    def test_warmup_function_executes(self, mock_connect):
        """Warmup function should execute with MySQL settings."""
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
        mock_connect.assert_called_once()
        
        # Verify connection parameters
        call_kwargs = mock_connect.call_args[1]
        assert call_kwargs['host'] == 'localhost'
        assert call_kwargs['port'] == 3306
        assert call_kwargs['connect_timeout'] == 1


class TestGracefulFailure(TestCase):
    """Test that connection failures are handled gracefully."""
    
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
    def test_operational_error_handled(self, mock_connect):
        """OperationalError should be caught and logged."""
        mock_connect.side_effect = pymysql.err.OperationalError(2003, "Can't connect")
        
        from myapp.apps import perform_mysql_warmup
        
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
    def test_mysql_error_handled(self, mock_connect):
        """MySQLError should be caught and logged."""
        mock_connect.side_effect = pymysql.err.MySQLError("Access denied")
        
        from myapp.apps import perform_mysql_warmup
        
        with self.assertLogs('myapp', level='WARNING') as log_context:
            result = perform_mysql_warmup()
        
        assert result is False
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
    def test_generic_exception_handled(self, mock_connect):
        """Generic exceptions should also be caught."""
        mock_connect.side_effect = RuntimeError("Unexpected error")
        
        from myapp.apps import perform_mysql_warmup
        
        with self.assertLogs('myapp', level='WARNING') as log_context:
            result = perform_mysql_warmup()
        
        assert result is False
        assert any('RuntimeError' in msg for msg in log_context.output)


class TestFeatureFlag(TestCase):
    """Test that feature flag controls warmup behavior."""
    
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
    @patch('myapp.apps.logger')
    def test_flag_disabled_prevents_warmup(self, mock_logger, mock_connect):
        """Disabled flag should prevent warmup even with MySQL."""
        from myapp.apps import MyAppConfig
        
        config = MyAppConfig.create('myapp')
        config.ready()
        
        mock_connect.assert_not_called()
        
        # Check logging indicated skip due to flag
        assert any(
            'flag is disabled' in str(call) or 'ENABLE_DB_WARMUP' in str(call)
            for call in mock_logger.info.call_args_list
        )


class TestPerformance(TestCase):
    """Test performance requirements."""
    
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
    def test_connect_timeout_enforced(self, mock_connect):
        """Warmup must use connect_timeout parameter."""
        mock_conn = MagicMock()
        mock_connect.return_value = mock_conn
        
        from myapp.apps import perform_mysql_warmup
        
        perform_mysql_warmup()
        
        call_kwargs = mock_connect.call_args[1]
        assert 'connect_timeout' in call_kwargs
        assert call_kwargs['connect_timeout'] == 1


class TestLogging(TestCase):
    """Test logging behavior."""
    
    @override_settings(
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        ENABLE_DB_WARMUP=False
    )
    def test_sqlite_logs_skip(self):
        """SQLite should log why warmup is skipped."""
        from myapp.apps import MyAppConfig
        
        config = MyAppConfig.create('myapp')
        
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
        ENABLE_DB_WARMUP=True
    )
    @patch('myapp.apps.pymysql.connect')
    def test_warmup_logs_attempt(self, mock_connect):
        """Warmup attempt should be logged."""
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


class TestEngineDetection(TestCase):
    """Test various database engine detection."""
    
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
        
        config = MyAppConfig.create('myapp')
        with self.assertLogs('myapp', level='INFO'):
            config.ready()
        
        mock_connect.assert_not_called()


if __name__ == '__main__':
    import pytest
    pytest.main([__file__, '-v'])
