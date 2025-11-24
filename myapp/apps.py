"""
App configuration for myapp with conditional MySQL warmup.

This refactored version respects Django settings and only attempts
MySQL connection warmup when:
1. The default database engine is MySQL
2. The ENABLE_DB_WARMUP feature flag is enabled
3. Connection failures are graceful with logging
"""
import logging
import os
import time

from django.apps import AppConfig
from django.conf import settings

logger = logging.getLogger(__name__)


def perform_mysql_warmup():
    """
    Attempt lightweight MySQL connectivity check.
    
    This function performs a quick connection attempt with a 1-second timeout.
    Failures are logged as warnings but do not raise exceptions.
    
    Returns:
        bool: True if connection successful, False if failed or skipped.
    """
    try:
        import pymysql
    except ImportError:
        logger.warning('[DB-WARMUP] PyMySQL not installed; skipping warmup')
        return False
    
    # Check if warmup is enabled
    warmup_enabled = os.environ.get('ENABLE_DB_WARMUP', '').lower() in ('1', 'true', 'yes')
    if not warmup_enabled:
        logger.debug('[DB-WARMUP] Warmup disabled; skipping')
        return False
    
    # Check if default engine is MySQL
    default_db = settings.DATABASES.get('default', {})
    engine = default_db.get('ENGINE', '')
    
    if 'mysql' not in engine.lower():
        logger.debug('[DB-WARMUP] Default engine is not MySQL; skipping')
        return False
    
    logger.info('[DB-WARMUP] Starting MySQL connectivity check')
    start_time = time.time()
    
    try:
        # Extract connection parameters from Django settings
        host = default_db.get('HOST', 'localhost')
        port = default_db.get('PORT', 3306)
        user = default_db.get('USER', 'root')
        password = default_db.get('PASSWORD', '')
        database = default_db.get('NAME', 'mysql')
        
        # Attempt connection with short timeout
        conn = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            charset='utf8mb4',
            connect_timeout=1,
        )
        conn.close()
        
        elapsed = time.time() - start_time
        logger.info(f'[DB-WARMUP] MySQL connectivity check successful ({elapsed:.2f}s)')
        return True
        
    except pymysql.Error as e:
        elapsed = time.time() - start_time
        logger.warning(
            f'[DB-WARMUP] MySQL connectivity check failed ({elapsed:.2f}s): '
            f'{type(e).__name__}: {str(e)}'
        )
        return False
    except Exception as e:
        elapsed = time.time() - start_time
        logger.warning(
            f'[DB-WARMUP] Unexpected error during warmup ({elapsed:.2f}s): '
            f'{type(e).__name__}: {str(e)}'
        )
        return False


class MyAppConfig(AppConfig):
    """Configuration for myapp."""
    name = 'myapp'
    verbose_name = 'My Application'

    def ready(self):
        """
        App initialization hook.
        
        Performs optional MySQL warmup if configured.
        This method respects Django DATABASES settings and the
        ENABLE_DB_WARMUP feature flag.
        """
        logger.info('MyApp is ready')
        perform_mysql_warmup()
