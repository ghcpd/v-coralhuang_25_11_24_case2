import logging
import os
from django.apps import AppConfig
from django.conf import settings


logger = logging.getLogger(__name__)


def perform_mysql_warmup(settings_module):
    """Attempt a lightweight MySQL connection warmup using PyMySQL.

    This is safe to call; failures are logged and not propagated.
    """
    try:
        import pymysql
        from pymysql.err import MySQLError
    except ImportError:
        logger.warning("[DB-WARMUP] PyMySQL not available; skipping warmup")
        return

    cfg = settings_module.DATABASES.get('default', {})
    host = cfg.get('HOST') or 'localhost'
    if not host:
        logger.info("[DB-WARMUP] No DB host configured; skipping warmup")
        return

    # Build kwargs from settings with sensible defaults
    conn_kwargs = {
        'host': host,
        'port': int(cfg.get('PORT') or 3306),
        'user': cfg.get('USER') or '',
        'password': cfg.get('PASSWORD') or '',
        'database': cfg.get('NAME') or '',
        'charset': 'utf8',
        'cursorclass': pymysql.cursors.DictCursor,
        'connect_timeout': 1,
    }

    logger.info("[DB-WARMUP] Attempting MySQL warmup to %s:%s", host, conn_kwargs['port'])
    try:
        conn = pymysql.connect(**conn_kwargs)
        conn.close()
        logger.info("[DB-WARMUP] Warmup successful")
    except MySQLError as err:
        logger.warning("[DB-WARMUP] Warmup failed: %s", type(err).__name__)
    except Exception as exc:
        # Fallback: unexpected error during warmup shouldn't block startup
        logger.warning("[DB-WARMUP] Unexpected warmup error: %s", type(exc).__name__)
        return
class MyAppConfig(AppConfig):
    name = "myapp"

    def ready(self):
        # Respect settings: only warmup if DB engine is MySQL and `ENABLE_DB_WARMUP` is true
        try:
            engine = settings.DATABASES['default'].get('ENGINE', '')
        except Exception:
            engine = ''

        # Determine if warmup is enabled via setting or env var
        # Accept either a Django setting or an environment variable to enable warmup
        enabled_flag_setting = getattr(settings, 'ENABLE_DB_WARMUP', False)
        enabled_flag_env = os.environ.get('ENABLE_DB_WARMUP', '') == '1'
        enabled_flag = bool(enabled_flag_setting or enabled_flag_env)

        if 'mysql' not in engine.lower():
            logger.info("[DB-WARMUP] Skipping warmup because DB engine is not MySQL: %s", engine)
            return

        if not enabled_flag:
            logger.info("[DB-WARMUP] ENABLE_DB_WARMUP not set; skipping warmup")
            return

        # Try the warmup but don't let it block startup
        perform_mysql_warmup(settings)

