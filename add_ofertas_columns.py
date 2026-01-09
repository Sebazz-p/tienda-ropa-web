import sqlite3
import os

DB_PATH = os.path.join("instance", "tienda.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Agregar en_oferta
try:
    cur.execute("ALTER TABLE productos ADD COLUMN en_oferta INTEGER DEFAULT 0")
    print("✅ Columna en_oferta agregada.")
except sqlite3.OperationalError:
    print("ℹ️ en_oferta ya existe.")

# Agregar descuento
try:
    cur.execute("ALTER TABLE productos ADD COLUMN descuento INTEGER DEFAULT 0")
    print("✅ Columna descuento agregada.")
except sqlite3.OperationalError:
    print("ℹ️ descuento ya existe.")

conn.commit()
conn.close()
print("✅ Listo.")
