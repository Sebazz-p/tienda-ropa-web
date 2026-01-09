import os
from flask import Flask
from routes.main_routes import main_bp

app = Flask(__name__)
app.secret_key = 'mi_clave_secreta'

app.config['DATABASE'] = os.path.join(app.instance_path, 'tienda.db')


os.makedirs(app.instance_path, exist_ok=True)

app.register_blueprint(main_bp)

if __name__ == "__main__":
    app.run(debug=True)
    from flask import Flask

app = Flask(__name__)

if __name__ == "__main__":
    app.run()

