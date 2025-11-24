# Original failing version preserved for reference
import pymysql
from django.apps import AppConfig

class MyAppConfig(AppConfig):
    name = "myapp"

    def ready(self):
        # ERROR: Hardcoded MySQL connection that breaks in local/test (SQLite) environments.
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
