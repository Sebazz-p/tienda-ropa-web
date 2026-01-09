import sqlite3
import os

DB_PATH = os.path.join("instance", "tienda.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# 1️⃣ Asegurar columna imagenes_extra
try:
    cur.execute("ALTER TABLE productos ADD COLUMN imagenes_extra TEXT")
    print("✅ Columna 'imagenes_extra' agregada.")
except sqlite3.OperationalError:
    print("ℹ️ La columna 'imagenes_extra' ya existe.")

# 2️⃣ Productos de ejemplo (con varias imágenes)
productos = [
    ("Camiseta Oversize Negra", "Camiseta premium de algodón", 25.99, 10,
     "camiseta_oversize_negra.jpg", ""),
    ("Pantalón Cargo", "Pantalón cargo de alta calidad", 45.50, 20,
     "pantalon_cargo.jpg", "")
]



# 3️⃣ Insertar SOLO si no existen
for p in productos:
    nombre = p[0]
    existe = cur.execute(
        "SELECT 1 FROM productos WHERE nombre = ?",
        (nombre,)
    ).fetchone()

    if not existe:
        cur.execute(
            "INSERT INTO productos "
            "(nombre, descripcion, precio, stock, imagen, imagenes_extra) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            p
        )
        

conn.commit()
conn.close()

print("✅ Productos insertados correctamente (sin duplicar).")
