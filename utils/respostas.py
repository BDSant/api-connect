"""
API Connect — padronização do envelope de resposta
--------------------------------------------------
Caminho: utils/respostas.py

Responsabilidade exclusiva: garantir que TODA resposta da API — de sucesso ou de
falha — apresente exatamente as mesmas chaves de nível superior. O cliente pode,
assim, escrever um único tratamento de resposta, sem inspecionar a forma do corpo
antes de saber como lê-lo.

Contrato determinístico:

    {
      "sucesso": bool,        sempre presente
      "dados":   any | null,  o recurso, a coleção, ou null em caso de falha
      "erros":   [ ... ]      lista vazia em caso de sucesso
    }

Cada item de "erros" tem a forma { "campo": str | null, "mensagem": str }, de modo
que o front-end consiga associar a mensagem ao campo correspondente do formulário.
"""

from flask import jsonify


def _envelope(sucesso_flag, dados=None, erros=None):
    """Monta o corpo da resposta com as três chaves obrigatórias."""
    return {
        "sucesso": sucesso_flag,
        "dados": dados,
        "erros": erros or [],
    }


def sucesso(dados, codigo=200):
    """Resposta de sucesso genérica (200 OK)."""
    return jsonify(_envelope(True, dados)), codigo


def criado(dados, location=None):
    """
    Resposta 201 Created.

    A semântica HTTP determina que, ao criar um recurso, o servidor informe onde
    ele passou a residir por meio do cabeçalho 'Location'. Sem ele, o cliente
    precisaria adivinhar a URI do recurso recém-criado.
    """
    resposta = jsonify(_envelope(True, dados))
    resposta.status_code = 201
    if location:
        resposta.headers["Location"] = location
    return resposta


def erro(mensagem, codigo, campo=None):
    """Resposta de falha com um único erro."""
    return erros([{"campo": campo, "mensagem": mensagem}], codigo)


def erros(lista, codigo):
    """
    Resposta de falha com múltiplos erros de validação.

    Devolver todos os problemas de uma vez evita o ciclo de tentativa e erro em
    que o cliente corrige um campo apenas para descobrir o próximo.
    """
    return jsonify(_envelope(False, None, lista)), codigo


def sem_conteudo():
    """
    Resposta 204 No Content.

    Único caso em que o envelope não se aplica: a especificação HTTP determina
    que 204 não tenha corpo algum, de modo que não há o que padronizar.
    """
    return "", 204
