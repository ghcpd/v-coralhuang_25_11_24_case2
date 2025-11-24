"""
Original hardcoded apps.py - BROKEN VERSION FOR REFERENCE

This is the original broken version that unconditionally attempts a MySQL
connection even when using SQLite, causing startup failures in local/test environments.

DO NOT USE - preserved for documentation purposes only.
"""
import pymysql
from django.apps import AppConfig


class MyAppConfig(AppConfig):
    name = "myapp"

    def ready(self):
        # ERROR: Hardcoded MySQL connection that breaks in local/test (SQLite) environments.
        # This will fail (host unreachable / access denied) when running locally.
        # Added low connect_timeout to make the failure fast instead of hanging.
        conn = pymysql.connect(
            host='1.2.3.4',
            port=3306,
            user='root',
            password='pass',
            database='db',
            charset='utf8',
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=1,
        )
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
