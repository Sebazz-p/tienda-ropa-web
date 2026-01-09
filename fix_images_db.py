import sqlite3, os

DB_PATH = os.path.join("instance", "tienda.db")
conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Cambiar nombre de imagen en el producto existente
cur.execute("""
UPDATE productos
SET imagen = ?
WHERE nombre = ?
""", ("camiseta_oversize_negra.jpg", "Camiseta Oversize Negra"))

conn.commit()
conn.close()
print("✅ Imagen actualizada en la BD.")
