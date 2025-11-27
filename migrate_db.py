import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

USER = os.getenv("user")
PASSWORD = os.getenv("password")
HOST = os.getenv("host")
PORT = os.getenv("port")
DBNAME = os.getenv("dbname")

try:
    connection = psycopg2.connect(
        user=USER,
        password=PASSWORD,
        host=HOST,
        port=PORT,
        dbname=DBNAME
    )
    connection.autocommit = True
    cursor = connection.cursor()

    # Add latencies column if it doesn't exist
    try:
        cursor.execute("ALTER TABLE frames ADD COLUMN IF NOT EXISTS latencies JSONB;")
        print("Added 'latencies' column.")
    except Exception as e:
        print(f"Error adding 'latencies' column: {e}")

    # Add nDet column if it doesn't exist (it should, but just in case)
    try:
        cursor.execute("ALTER TABLE frames ADD COLUMN IF NOT EXISTS nDet INTEGER;")
        print("Added 'nDet' column.")
    except Exception as e:
        print(f"Error adding 'nDet' column: {e}")

    cursor.close()
    connection.close()
    print("Migration completed.")

except Exception as e:
    print(f"Database connection failed: {e}")
