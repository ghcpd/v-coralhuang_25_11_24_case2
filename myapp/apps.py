"""
MyApp configuration with conditional MySQL warmup.

FIXED VERSION - Addresses COMP-001 compatibility issue.
This implementation respects Django's configured database backend and only
performs optional MySQL warmup when explicitly enabled via feature flag.
"""

import logging
import pymysql
from django.apps import AppConfig
from django.conf import settings

logger = logging.getLogger(__name__)


def perform_mysql_warmup():
    """
    Perform an optional lightweight MySQL connection warmup.
    
    This function attempts a quick connectivity check to warm up the MySQL
    connection pool. It's designed to fail gracefully without blocking startup.
    
    Returns:
        bool: True if warmup succeeded, False otherwise.
    """
    logger.info("[DB-WARMUP] Starting MySQL warmup check")
    
    try:
        # Extract connection parameters from Django settings
        db_config = settings.DATABASES.get('default', {})
        
        # Use settings if available, otherwise fallback to environment/defaults
        host = db_config.get('HOST', 'localhost')
        port = db_config.get('PORT', 3306)
        user = db_config.get('USER', 'root')
        password = db_config.get('PASSWORD', '')
        database = db_config.get('NAME', 'mysql')
        
        # Attempt connection with strict timeout to prevent blocking
        conn = pymysql.connect(
            host=host,
            port=int(port),
            user=user,
            password=password,
            database=database,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=1,  # Fail fast if host is unreachable
        )
        
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1 AS health_check")
                result = cursor.fetchone()
                logger.info("[DB-WARMUP] MySQL warmup successful: %s", result)
                return True
                
    except pymysql.err.OperationalError as e:
        logger.warning(
            "[DB-WARMUP] MySQL warmup failed (OperationalError): %s. "
            "Application will continue normally.", str(e)
        )
        return False
    except pymysql.err.MySQLError as e:
        logger.warning(
            "[DB-WARMUP] MySQL warmup failed (MySQLError): %s. "
            "Application will continue normally.", str(e)
        )
        return False
    except Exception as e:
        logger.warning(
            "[DB-WARMUP] MySQL warmup failed (%s): %s. "
            "Application will continue normally.", 
            type(e).__name__, str(e)
        )
        return False


class MyAppConfig(AppConfig):
    """
    Application configuration for MyApp.
    
    Implements conditional database warmup that:
    - Respects the configured database backend
    - Only runs when explicitly enabled via ENABLE_DB_WARMUP flag
    - Fails gracefully without blocking application startup
    """
    
    name = "myapp"
    default_auto_field = 'django.db.models.BigAutoField'

    def ready(self):
        """
        Called when Django starts.
        
        Performs optional MySQL warmup only when:
        1. The default database engine is MySQL
        2. The ENABLE_DB_WARMUP feature flag is enabled
        
        This prevents the hardcoded connection issue (COMP-001) that caused
        startup delays in SQLite/local environments.
        """
        # Check if the default database engine is MySQL
        db_config = settings.DATABASES.get('default', {})
        engine = db_config.get('ENGINE', '')
        is_mysql = 'mysql' in engine.lower()
        
        # Check if warmup is enabled via feature flag
        warmup_enabled = getattr(settings, 'ENABLE_DB_WARMUP', False)
        
        logger.info(
            "[DB-WARMUP] Ready check - Engine: %s, MySQL: %s, Warmup enabled: %s",
            engine, is_mysql, warmup_enabled
        )
        
        if not is_mysql:
            logger.info(
                "[DB-WARMUP] Skipping warmup - not using MySQL (engine: %s)",
                engine
            )
            return
        
        if not warmup_enabled:
            logger.info(
                "[DB-WARMUP] Skipping warmup - ENABLE_DB_WARMUP flag is disabled"
            )
            return
        
        # Both conditions met: perform warmup
        logger.info("[DB-WARMUP] Conditions met, attempting warmup")
        perform_mysql_warmup()
