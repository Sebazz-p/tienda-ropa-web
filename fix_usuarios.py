import sqlite3
import os

DB_PATH = os.path.join("instance", "tienda.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# ⚠️ borra tabla usuarios si existe
cur.execute("DROP TABLE IF EXISTS usuarios")

# ✅ crea tabla correcta
cur.execute("""
CREATE TABLE usuarios (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL
)
""")

conn.commit()
conn.close()
print("✅ Tabla usuarios recreada correctamente.")
