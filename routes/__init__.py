"""Registro centralizado dos blueprints da aplicação."""

from routes.usuarios_routes import usuarios_bp


def registrar_rotas(app):
    app.register_blueprint(usuarios_bp, url_prefix="/api/usuarios")
