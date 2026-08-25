"""Parâmetros de configuração da aplicação, segregados por ambiente."""

import os


class Config:
    """Configuração base, comum a todos os ambientes."""

    JSON_AS_ASCII = False
    PORT = int(os.getenv("PORT", 5000))
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    DEBUG = False


class ProductionConfig(Config):
    DEBUG = False


AMBIENTES = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def obter_config(nome=None):
    nome = nome or os.getenv("FLASK_ENV", "development")
    return AMBIENTES.get(nome, DevelopmentConfig)
