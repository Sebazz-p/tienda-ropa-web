import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join("instance", "tienda.db")

email = input("Email del admin: ").strip().lower()
new_password = input("Nueva contraseña: ").strip()

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

hashed = generate_password_hash(new_password)

cur.execute(
    "UPDATE usuarios SET password_hash = ? WHERE email = ?",
    (hashed, email)
)
conn.commit()

if cur.rowcount == 0:
    print("❌ No existe un usuario con ese email.")
else:
    print("✅ Contraseña actualizada correctamente.")

conn.close()
