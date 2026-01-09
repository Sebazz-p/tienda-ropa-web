import sqlite3
import os

DB_PATH = os.path.join("instance", "tienda.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Ejemplo: poner en oferta por nombre
cur.execute("UPDATE productos SET en_oferta = 1, descuento = 20 WHERE nombre = ?", ("Camiseta Oversize Negra",))
cur.execute("UPDATE productos SET en_oferta = 1, descuento = 15 WHERE nombre = ?", ("Hoodie Beige",))

conn.commit()
conn.close()
print("✅ Productos marcados como ofertas.")
