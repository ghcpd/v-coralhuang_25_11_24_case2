import pymysql
from django.apps import AppConfig

class MyAppConfigHardcoded(AppConfig):
    name = "myapp"

    def ready(self):
        # ORIGINAL hardcoded behavior kept for reference/testing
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
