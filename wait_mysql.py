"""Wait for MySQL to be ready, exit 0 if connected, exit 1 if timeout."""
import pymysql
import time

for i in range(30):
    try:
        conn = pymysql.connect(
            host='localhost', port=3306,
            user='pet_admin', password='pet123456',
            database='pet_health'
        )
        conn.close()
        exit(0)
    except Exception:
        time.sleep(1)

exit(1)
