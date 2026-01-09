import sqlite3
import os

DB_PATH = os.path.join("instance", "tienda.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

try:
    cur.execute("ALTER TABLE usuarios ADD COLUMN is_admin INTEGER DEFAULT 0")
    print("✅ Columna is_admin agregada.")
except sqlite3.OperationalError:
    print("ℹ️ La columna is_admin ya existe.")

conn.commit()
conn.close()
print("✅ Listo.")
