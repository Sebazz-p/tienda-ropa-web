from app import create_app
from models.models import init_db

app = create_app()

with app.app_context():
    init_db()
    print("Base de datos creada correctamente.")
