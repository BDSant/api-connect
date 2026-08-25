"""API Connect — ponto de entrada: cria, configura e executa a aplicação."""

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

from config import obter_config
from middlewares import error_handler, json_middleware
from routes import registrar_rotas

load_dotenv()


def create_app(ambiente=None):
    app = Flask(__name__)
    app.config.from_object(obter_config(ambiente))

    CORS(app)
    json_middleware.registrar(app)
    error_handler.registrar(app)
    registrar_rotas(app)

    return app


app = create_app()

if __name__ == "__main__":
    porta = app.config["PORT"]
    print(f"API Connect em execucao em http://127.0.0.1:{porta}")
    app.run(host="0.0.0.0", port=porta, debug=app.config["DEBUG"])
