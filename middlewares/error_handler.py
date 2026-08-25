"""Tratadores globais de erro: preservam o envelope JSON também nas falhas."""

from utils.respostas import erro


def registrar(app):
    @app.errorhandler(404)
    def nao_encontrado(_e):
        return erro("recurso nao encontrado", 404)

    @app.errorhandler(405)
    def metodo_nao_permitido(_e):
        return erro("metodo nao permitido", 405)

    @app.errorhandler(500)
    def erro_interno(_e):
        return erro("erro interno do servidor", 500)
