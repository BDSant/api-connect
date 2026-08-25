"""
API Connect — rotas da entidade Usuário
---------------------------------------
Caminho: routes/usuarios_routes.py

Responsabilidade exclusiva: traduzir o protocolo HTTP em chamadas de função.
Esta é a única camada que conhece método, caminho, query string e corpo da
requisição. Nenhuma regra de negócio e nenhum acesso a dados residem aqui —
cada função se resume a extrair a entrada e delegar ao controlador.

Recurso: /api/usuarios   (prefixo aplicado em routes/__init__.py)

    GET  /api/usuarios          -> 200 OK          lista a coleção
    GET  /api/usuarios?cargo=X  -> 200 OK          lista filtrada
    GET  /api/usuarios/<id>     -> 200 OK | 404    recupera um usuário
    POST /api/usuarios          -> 201 Created     cadastra um usuário
                                   400 | 409       carga invalida | conflito
"""

from flask import Blueprint, request

from controllers import usuarios_controller as controlador

usuarios_bp = Blueprint("usuarios", __name__)


@usuarios_bp.get("")
def listar():
    """
    GET /api/usuarios — listagem da coleção.

    Método seguro e idempotente: não altera o estado do servidor e pode ser
    repetido indefinidamente com o mesmo efeito. O filtro opcional trafega pela
    query string, e não pelo corpo, pois requisições GET não possuem payload.
    Retorno: 200 OK com um array JSON.
    """
    return controlador.listar_usuarios(cargo=request.args.get("cargo"))


@usuarios_bp.get("/<int:identificador>")
def obter(identificador):
    """
    GET /api/usuarios/<id> — recuperação de um recurso individual.

    O identificador integra o caminho da URI, e não a query string, porque
    identifica o recurso em si em vez de filtrá-lo.
    Retorno: 200 OK com o objeto, ou 404 Not Found se inexistente.
    """
    return controlador.obter_usuario(identificador)


@usuarios_bp.post("")
def criar():
    """
    POST /api/usuarios — cadastro de um novo usuário.

    Método não idempotente: cada chamada cria um recurso distinto. É dirigido à
    coleção, e não a um item, porque o identificador é atribuído pelo servidor.
    O corpo já chega validado pelo middleware global de parsing JSON, de modo que
    'silent=True' apenas evita o levantamento de exceção em corpo ausente.
    Retorno: 201 Created com o recurso e o cabeçalho Location; 400 Bad Request
    para carga inválida; 409 Conflict para e-mail já cadastrado.
    """
    return controlador.criar_usuario(request.get_json(silent=True) or {})


@usuarios_bp.put("/<int:identificador>")
def substituir(identificador):
    """
    PUT /api/usuarios/<id> — substituição integral do recurso.

    Método idempotente: repetir a mesma requisição produz sempre o mesmo estado
    final. Por representar o recurso por inteiro, exige os campos obrigatórios;
    campos omitidos voltam ao valor padrão, e não são preservados.
    Retorno: 200 OK com a nova representação; 400, 404 ou 409 conforme o caso.
    """
    return controlador.atualizar_usuario(
        identificador, request.get_json(silent=True) or {}, parcial=False
    )


@usuarios_bp.patch("/<int:identificador>")
def alterar(identificador):
    """
    PATCH /api/usuarios/<id> — alteração parcial do recurso.

    Aplica somente os campos presentes no corpo, preservando os demais. É a
    escolha correta quando o cliente deseja mudar um único atributo sem precisar
    reenviar a representação completa.
    Retorno: 200 OK com a nova representação; 400, 404 ou 409 conforme o caso.
    """
    return controlador.atualizar_usuario(
        identificador, request.get_json(silent=True) or {}, parcial=True
    )


@usuarios_bp.delete("/<int:identificador>")
def excluir(identificador):
    """
    DELETE /api/usuarios/<id> — remoção do recurso.

    Método idempotente quanto ao estado final: após a primeira exclusão o
    recurso deixa de existir, e chamadas subsequentes encontram 404. A resposta
    de sucesso não possui corpo.
    Retorno: 204 No Content; 404 Not Found se o registro não existir.
    """
    return controlador.remover_usuario(identificador)
