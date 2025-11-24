"""MyApp application configuration.

This module replaces the previous hardcoded MySQL connect at startup.
It implements a conditional, opt-in warmup that only runs when the
project is configured to use a MySQL backend and the feature flag
ENABLE_DB_WARMUP is set.

The original failing hardcoded connection has been preserved in
`myapp/apps_hardcoded.py` for reference.
"""

import logging
import os
from typing import Mapping, Any

from django.apps import AppConfig
from django.conf import settings as django_settings

LOGGER = logging.getLogger(__name__)


def perform_mysql_warmup(database_settings: Mapping[str, Any]) -> None:
    """Attempt a quick, non-blocking MySQL connectivity warmup.

    This function will import PyMySQL lazily, so it does not require the
    dependency unless the warmup is actually exercised.
    """
    try:
        import pymysql
    except Exception:  # pragma: no cover - exercised by tests when monkeypatched
        LOGGER.warning('[DB-WARMUP] pymysql not available, skipping warmup')
        return

    host = database_settings.get('HOST') or 'localhost'
    port = int(database_settings.get('PORT') or 3306)
    user = database_settings.get('USER') or database_settings.get('USER') or ''
    password = database_settings.get('PASSWORD') or ''
    database = database_settings.get('NAME') or None

    LOGGER.info('[DB-WARMUP] Starting MySQL warmup to %s:%s', host, port)
    try:
        conn = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            connect_timeout=1,
        )
        try:
            with conn.cursor() as cur:
                cur.execute('SELECT 1')
        finally:
            conn.close()
        LOGGER.info('[DB-WARMUP] Warmup to %s:%s succeeded', host, port)
    except Exception as exc:  # catch pymysql and network errors only here
        LOGGER.warning('[DB-WARMUP] Warmup failed: %s: %s', exc.__class__.__name__, exc)


class MyAppConfig(AppConfig):
    name = "myapp"

    def ready(self):
        # Read configured settings safely; if settings are not configured skip.
        if not getattr(django_settings, 'DATABASES', None):
            LOGGER.info('[DB-WARMUP] Django settings not configured, skipping warmup')
            return

        default_db = django_settings.DATABASES.get('default', {})
        engine = default_db.get('ENGINE', '')

        enabled_env = os.environ.get('ENABLE_DB_WARMUP')
        enabled_setting = getattr(django_settings, 'ENABLE_DB_WARMUP', None)
        enabled = bool(enabled_env == '1' or enabled_setting)

        # Only attempt when using MySQL and explicitly enabled
        if 'mysql' not in engine.lower():
            LOGGER.info('[DB-WARMUP] DB engine is not MySQL (%s), skipping', engine)
            return

        if not enabled:
            LOGGER.info('[DB-WARMUP] Warmup disabled by feature flag')
            return

        # Non-fatal connectivity attempt
        try:
            perform_mysql_warmup(default_db)
        except Exception as exc:  # last resort; don't crash the app
            LOGGER.warning('[DB-WARMUP] Unexpected error during warmup: %s: %s', exc.__class__.__name__, exc)

