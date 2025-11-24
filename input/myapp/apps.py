import logging
import os
from django.apps import AppConfig
from django.conf import settings

logger = logging.getLogger(__name__)


def _env_flag_enabled():
    val = os.environ.get('ENABLE_DB_WARMUP', '')
    return val in ('1', 'true', 'True', 'TRUE')


def perform_mysql_warmup(connect_timeout=1):
    """Attempt a lightweight MySQL connect+SELECT to warm connections.

    Non-fatal on any error; exceptions from pymysql are caught and logged.
    """
    try:
        import pymysql
    except ImportError as exc:  # pragma: no cover - very unlikely in tests
        logger.warning('[DB-WARMUP] pymysql not available: %s', exc)
        return

    try:
        logger.info('[DB-WARMUP] attempting lightweight warmup')
        conn = pymysql.connect(
            host=os.environ.get('DB_WARMUP_HOST', '127.0.0.1'),
            port=int(os.environ.get('DB_WARMUP_PORT', 3306)),
            user=os.environ.get('DB_WARMUP_USER', ''),
            password=os.environ.get('DB_WARMUP_PASSWORD', ''),
            database=os.environ.get('DB_WARMUP_DATABASE', ''),
            charset='utf8',
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=connect_timeout,
        )
        with conn.cursor() as cur:
            cur.execute('SELECT 1')
        logger.info('[DB-WARMUP] warmup succeeded')
    except getattr(__import__('pymysql', fromlist=['err']), 'MySQLError', Exception) as exc:
        # Catch PyMySQL errors specifically; do not propagate.
        logger.warning('[DB-WARMUP] warmup failed (%s): %s', exc.__class__.__name__, exc)


class MyAppConfig(AppConfig):
    name = 'myapp'

    def ready(self):
        # Respect configured database engine and feature flag.
        try:
            engine = settings.DATABASES.get('default', {}).get('ENGINE', '')
        except Exception:
            engine = ''

        flag = getattr(settings, 'ENABLE_DB_WARMUP', None)
        use_flag = flag if isinstance(flag, bool) else _env_flag_enabled()

        if 'mysql' not in engine.lower():
            logger.info('[DB-WARMUP] skipped: default DB engine is not MySQL: %r', engine)
            return

        if not use_flag:
            logger.info('[DB-WARMUP] skipped: warmup feature flag not enabled')
            return

        # Attempt a quick warmup but don't block startup for long.
        perform_mysql_warmup(connect_timeout=1)
