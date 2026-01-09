import sqlite3
import os

DB_PATH = os.path.join("instance", "tienda.db")

email_admin = input("Escribe el email del usuario que será admin: ").strip().lower()

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.execute("UPDATE usuarios SET is_admin = 1 WHERE email = ?", (email_admin,))
conn.commit()

if cur.rowcount == 0:
    print("❌ No se encontró un usuario con ese email.")
else:
    print("✅ Usuario marcado como ADMIN.")

conn.close()
