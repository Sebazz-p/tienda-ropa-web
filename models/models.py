import sqlite3
from flask import current_app

def get_db():
    db = sqlite3.connect(
        current_app.config['DATABASE'],
        detect_types=sqlite3.PARSE_DECLTYPES
    )
    db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    try:
        with current_app.open_resource('schema.sql') as f:
            db.executescript(f.read().decode('utf-8'))
        db.commit()  # ✅ guarda los cambios (creación de tablas)
    finally:
        db.close()   # ✅ cierra la conexión
