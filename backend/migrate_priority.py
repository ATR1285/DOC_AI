import sqlite3
import os

db_path = 'docai_local.db'
if not os.path.exists(db_path):
    print(f"Database {db_path} not found.")
    exit(0)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()
try:
    cursor.execute('ALTER TABLE documents ADD COLUMN priority VARCHAR(20)')
    print('Column priority added.')
except sqlite3.OperationalError as e:
    if "duplicate column name" in str(e).lower():
        print("Column priority already exists.")
    else:
        print(f"Error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")

conn.commit()
conn.close()
