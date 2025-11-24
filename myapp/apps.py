import logging
import os

from django.apps import AppConfig
from django.conf import settings

try:
    import pymysql
except ImportError:  # pragma: no cover
    pymysql = None

logger = logging.getLogger(__name__)

_warmup_done = False


def _is_mysql_engine(engine: str) -> bool:
    return bool(engine) and 'mysql' in engine.lower()


def _is_warmup_enabled() -> bool:
    # Env var takes precedence
    env_val = os.getenv('ENABLE_DB_WARMUP')
    if env_val is not None:
        return env_val.lower() in ('1', 'true', 'yes', 'on')
    return bool(getattr(settings, 'ENABLE_DB_WARMUP', False))


def perform_mysql_warmup(force: bool = False) -> bool:
    """
    Attempt a lightweight MySQL connectivity check if configured and enabled.
    Returns True if a warmup was attempted (regardless of success), False if skipped.
    """
    global _warmup_done

    if _warmup_done and not force:
        logger.debug("[DB-WARMUP] Warmup already performed; skipping.")
        return False

    if not _is_warmup_enabled():
        logger.info("[DB-WARMUP] Skipped: feature flag disabled.")
        return False

    if not hasattr(settings, 'DATABASES'):
        logger.warning("[DB-WARMUP] Skipped: settings.DATABASES missing.")
        return False

    db = settings.DATABASES.get('default', {})
    engine = db.get('ENGINE', '')
    if not _is_mysql_engine(engine):
        logger.info("[DB-WARMUP] Skipped: default engine is not MySQL (%s).", engine)
        return False

    if pymysql is None:
        logger.warning("[DB-WARMUP] Skipped: PyMySQL not installed.")
        return False

    conn_kwargs = {
        'host': db.get('HOST') or 'localhost',
        'port': int(db.get('PORT') or 3306),
        'user': db.get('USER') or None,
        'password': db.get('PASSWORD') or None,
        'database': db.get('NAME') or None,
        'charset': db.get('OPTIONS', {}).get('charset', 'utf8mb4'),
        'cursorclass': pymysql.cursors.Cursor,
        'connect_timeout': 1,
        'read_timeout': 1,
        'write_timeout': 1,
    }

    logger.info("[DB-WARMUP] Starting MySQL warmup to %s:%s...", conn_kwargs['host'], conn_kwargs['port'])
    try:
        conn = pymysql.connect(**conn_kwargs)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        finally:
            conn.close()
        logger.info("[DB-WARMUP] Warmup succeeded.")
        _warmup_done = True
        return True
    except pymysql.MySQLError as exc:  # noqa: BLE001
        logger.warning("[DB-WARMUP] Warmup failed: %s: %s", exc.__class__.__name__, exc)
        # Do not raise; non-fatal
        return True


class MyAppConfig(AppConfig):
    name = "myapp"

    def ready(self):
        # Perform conditional warmup; failures are non-fatal
        perform_mysql_warmup()
