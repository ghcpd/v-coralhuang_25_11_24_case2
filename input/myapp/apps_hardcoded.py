import pymysql

"""Preserved failing hardcoded behavior for reference.

This module intentionally duplicates the previous hardcoded MySQL
connection used in the failing scenario.
"""

def run_hardcoded_check():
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
        cur.execute('SELECT 1')
