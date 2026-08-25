"""
API Connect — controlador da entidade Usuário
---------------------------------------------
Caminho: controllers/usuarios_controller.py

Responsabilidade exclusiva: aplicar as regras de validação e de negócio e decidir
qual código de status HTTP representa cada desfecho. O controlador não conhece a
rota que o acionou nem o formato físico de armazenamento — solicita a persistência
ao repositório por meio de uma interface abstrata, e devolve todas as respostas
pelo envelope padronizado de utils/respostas.py.
"""

import re

from data import repositorio
from utils.respostas import criado, erro, erros, sem_conteudo, sucesso

COLECAO = "usuarios"
CAMPOS_OBRIGATORIOS = ("nome", "email")
CARGO_PADRAO = "Nao informado"
PADRAO_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")
TAMANHO_MINIMO_NOME = 3
TAMANHO_MAXIMO_NOME = 80
MENSAGEM_CONFLITO = "e-mail ja cadastrado"


# ---------------------------------------------------------------------------
# Validação — reutilizada pelo cadastro (POST) e pela atualização (PUT/PATCH)
# ---------------------------------------------------------------------------
def _email_em_uso(email, identificador=None):
    """
    Verifica se o e-mail já pertence a algum usuário.

    'identificador' exclui da comparação o próprio registro em edição — sem isso,
    um PUT que mantém o e-mail atual seria rejeitado como duplicado.
    """
    return any(
        u.get("email", "").lower() == email and u["id"] != identificador
        for u in repositorio.listar(COLECAO)
    )


def _validar(payload, parcial=False, identificador=None):
    """
    Valida a carga recebida e devolve a lista de erros encontrados.

    Uma lista vazia significa carga válida. Todos os problemas são acumulados em
    uma única passagem, em vez de interromper na primeira falha: o cliente recebe
    de uma só vez tudo o que precisa corrigir.

    parcial=True (PATCH) dispensa a presença dos campos obrigatórios, mas mantém
    a validação de formato sobre os campos efetivamente enviados.
    """
    if not isinstance(payload, dict) or not payload:
        return [{"campo": None, "mensagem": "corpo da requisicao ausente ou invalido"}]

    encontrados = []

    # 1. Presença dos campos essenciais
    if not parcial:
        for campo in CAMPOS_OBRIGATORIOS:
            if not str(payload.get(campo, "")).strip():
                encontrados.append(
                    {"campo": campo, "mensagem": f"o campo '{campo}' e obrigatorio"}
                )

    # 2. Formato e limites do nome
    if "nome" in payload:
        nome = str(payload["nome"]).strip()
        if nome and not TAMANHO_MINIMO_NOME <= len(nome) <= TAMANHO_MAXIMO_NOME:
            encontrados.append(
                {
                    "campo": "nome",
                    "mensagem": (
                        f"o nome deve ter entre {TAMANHO_MINIMO_NOME} e "
                        f"{TAMANHO_MAXIMO_NOME} caracteres"
                    ),
                }
            )

    # 3. Formato do e-mail e unicidade
    if "email" in payload:
        email = str(payload["email"]).strip().lower()
        if email and not PADRAO_EMAIL.match(email):
            encontrados.append(
                {"campo": "email", "mensagem": "formato de e-mail invalido"}
            )
        elif email and _email_em_uso(email, identificador):
            encontrados.append({"campo": "email", "mensagem": MENSAGEM_CONFLITO})

    return encontrados


def _e_conflito(lista):
    """Distingue a violação de unicidade (409) dos demais erros de forma (400)."""
    return any(item["mensagem"] == MENSAGEM_CONFLITO for item in lista)


# ---------------------------------------------------------------------------
# GET /api/usuarios  ->  200 OK
# ---------------------------------------------------------------------------
def listar_usuarios(cargo=None):
    """
    Lista a coleção de usuários, opcionalmente filtrada por cargo.

    Devolve sempre 200 OK. Uma coleção vazia é um resultado legítimo da consulta,
    e não a ausência do recurso: o endpoint existe mesmo quando nenhum registro
    satisfaz o filtro, de modo que 404 seria semanticamente incorreto.
    """
    usuarios = repositorio.listar(COLECAO)

    if cargo:
        usuarios = [u for u in usuarios if u.get("cargo", "").lower() == cargo.lower()]

    return sucesso(usuarios, 200)


# ---------------------------------------------------------------------------
# GET /api/usuarios/<id>  ->  200 OK | 404 Not Found
# ---------------------------------------------------------------------------
def obter_usuario(identificador):
    """Recupera um usuário específico pelo identificador."""
    usuario = repositorio.buscar_por_id(COLECAO, identificador)

    if usuario is None:
        return erro("usuario nao encontrado", 404)

    return sucesso(usuario, 200)


# ---------------------------------------------------------------------------
# POST /api/usuarios  ->  201 Created | 400 Bad Request | 409 Conflict
# ---------------------------------------------------------------------------
def criar_usuario(payload):
    """
    Cadastra um novo usuário.

    Fluxo: valida a carga inteira, decide o status pela natureza da falha e, se
    aprovada, normaliza os campos antes de persistir.

        201 Created     -> recurso criado, com 'Location' apontando para a URI;
        400 Bad Request -> carga malformada: campo essencial ausente ou formato
                           inválido;
        409 Conflict    -> a carga é bem formada, mas colide com o estado atual
                           do recurso (e-mail já cadastrado).
    """
    falhas = _validar(payload, parcial=False)

    if falhas:
        return erros(falhas, 409 if _e_conflito(falhas) else 400)

    novo_usuario = {
        "nome": str(payload["nome"]).strip(),
        "email": str(payload["email"]).strip().lower(),
        "cargo": str(payload.get("cargo") or CARGO_PADRAO).strip(),
    }

    usuario_persistido = repositorio.inserir(COLECAO, novo_usuario)

    return criado(
        usuario_persistido,
        location=f"/api/usuarios/{usuario_persistido['id']}",
    )


# ---------------------------------------------------------------------------
# PUT/PATCH /api/usuarios/<id> -> 200 OK | 400 | 404 Not Found | 409 Conflict
# ---------------------------------------------------------------------------
def atualizar_usuario(identificador, payload, parcial=False):
    """
    Edita um usuário existente.

    parcial=False (PUT)   -> substituição integral: exige os campos obrigatórios.
    parcial=True  (PATCH) -> alteração parcial: valida apenas o que foi enviado.

    A existência é verificada ANTES da validação de conteúdo: um corpo inválido
    dirigido a um id inexistente deve responder 404, e não 400, pois o problema
    primário é o recurso não existir.
    """
    if repositorio.buscar_por_id(COLECAO, identificador) is None:
        return erro("usuario nao encontrado", 404)

    falhas = _validar(payload, parcial=parcial, identificador=identificador)

    if falhas:
        return erros(falhas, 409 if _e_conflito(falhas) else 400)

    campos = {}

    if "nome" in payload:
        campos["nome"] = str(payload["nome"]).strip()

    if "email" in payload:
        campos["email"] = str(payload["email"]).strip().lower()

    if "cargo" in payload:
        campos["cargo"] = str(payload["cargo"] or CARGO_PADRAO).strip()
    elif not parcial:
        campos["cargo"] = CARGO_PADRAO

    atualizado = repositorio.atualizar(
        COLECAO, identificador, campos, substituir=not parcial
    )

    if atualizado is None:
        return erro("usuario nao encontrado", 404)

    return sucesso(atualizado, 200)


# ---------------------------------------------------------------------------
# DELETE /api/usuarios/<id> -> 204 No Content | 404 Not Found
# ---------------------------------------------------------------------------
def remover_usuario(identificador):
    """
    Exclui um usuário.

    O repositório devolve False quando nada foi excluído, e essa distinção é o
    que diferencia 204 de 404: responder 204 para um id inexistente informaria
    ao cliente que algo foi removido quando nada existia.
    """
    if not repositorio.remover(COLECAO, identificador):
        return erro("usuario nao encontrado", 404)

    return sem_conteudo()
