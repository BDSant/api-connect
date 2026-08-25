"""Middleware global de parsing e validação do corpo JSON."""

from flask import request

from utils.respostas import erro

METODOS_COM_CORPO = ("POST", "PUT", "PATCH")


def registrar(app):
    @app.before_request
    def interpretar_corpo_json():
        if request.method not in METODOS_COM_CORPO or not request.data:
            return None
        if not request.is_json:
            return erro("Content-Type deve ser application/json", 415)
        try:
            request.get_json()
        except Exception:
            return erro("corpo JSON malformado", 400)
        return None
