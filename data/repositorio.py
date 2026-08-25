"""
API Connect — camada de persistência simulada
---------------------------------------------
Caminho: data/repositorio.py

Responsabilidade exclusiva: isolar do restante da aplicação todo o acesso ao
armazenamento. Nenhuma outra camada conhece o formato físico dos dados, de modo
que a futura troca do arquivo JSON por um banco relacional exija reescrever
apenas este módulo.

Estratégia de persistência: os registros residem em arquivos JSON dentro da
própria pasta 'data/'. Na primeira execução, caso o arquivo não exista, ele é
criado a partir da coleção-semente (SEED) mantida em memória.
"""

import json
import os
from threading import Lock

# Diretório da própria camada de dados, resolvido em caminho absoluto para que
# a aplicação funcione independentemente do diretório de onde foi executada.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Lock de escrita: previne corrupção do arquivo em requisições concorrentes.
_lock = Lock()

# ---------------------------------------------------------------------------
# Coleção-semente: estrutura inicial em memória, usada apenas para materializar
# o arquivo JSON na primeira execução da aplicação.
# ---------------------------------------------------------------------------
SEED = {
    "usuarios": [
        {"id": 1, "nome": "Ana Ribeiro", "email": "ana@connect.dev", "cargo": "Analista"},
        {"id": 2, "nome": "Bruno Tavares", "email": "bruno@connect.dev", "cargo": "Desenvolvedor"},
    ]
}


def _caminho(colecao):
    """Devolve o caminho absoluto do arquivo JSON de uma coleção."""
    return os.path.join(BASE_DIR, f"{colecao}.json")


def _gravar(colecao, registros):
    """Serializa a coleção completa de volta ao arquivo JSON."""
    with open(_caminho(colecao), "w", encoding="utf-8") as arquivo:
        json.dump(registros, arquivo, ensure_ascii=False, indent=2)


def _carregar(colecao):
    """
    Carrega a coleção do disco.

    Se o arquivo ainda não existir, materializa-o a partir do SEED; se existir
    mas estiver corrompido ou vazio, devolve uma lista vazia em vez de derrubar
    a aplicação na inicialização.
    """
    caminho = _caminho(colecao)

    if not os.path.exists(caminho):
        registros = SEED.get(colecao, [])
        _gravar(colecao, registros)
        return registros

    try:
        with open(caminho, encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except (json.JSONDecodeError, ValueError):
        return []


def _proximo_id(registros):
    """
    Geração de identificador incremental.

    Técnica adotada: o próximo id é o maior id presente na coleção acrescido de
    uma unidade — max(ids) + 1 — com 'default=0' cobrindo a coleção vazia, caso
    em que o primeiro registro recebe o id 1.

    A escolha por max()+1 em vez de len()+1 é deliberada. Com len()+1, a exclusão
    de um registro intermediário faria o contador regredir e colidir com um id já
    existente: removido o id 1 de [1, 2, 3], o comprimento passa a 2 e o próximo
    id seria 3 — que ainda está em uso. O maior id da coleção, ao contrário, nunca
    colide com um registro vivo.

    Limitação conhecida: excluído o registro de maior id, esse valor volta a ser
    emitido na próxima inserção. Para o MVP isso é aceitável, pois o id não é
    referenciado externamente. A solução definitiva é um contador sequencial
    persistido, papel que caberá à coluna AUTO_INCREMENT do banco relacional que
    substituirá esta camada, ou o uso de 'uuid.uuid4()' — identificador único
    global, que dispensa a leitura prévia da coleção e é indicado quando houver
    escrita concorrente entre processos distintos.
    """
    return max((registro["id"] for registro in registros), default=0) + 1


# ---------------------------------------------------------------------------
# Operações públicas — interface consumida pelos controladores
# ---------------------------------------------------------------------------
def listar(colecao):
    """Devolve todos os registros da coleção."""
    with _lock:
        return _carregar(colecao)


def buscar_por_id(colecao, identificador):
    """Devolve um registro pelo identificador, ou None se inexistente."""
    return next(
        (r for r in listar(colecao) if r["id"] == identificador),
        None,
    )


def inserir(colecao, registro):
    """Persiste um novo registro, atribuindo-lhe o próximo identificador."""
    with _lock:
        registros = _carregar(colecao)
        registro["id"] = _proximo_id(registros)
        registros.append(registro)
        _gravar(colecao, registros)
    return registro


def _indice_por_id(registros, identificador):
    """
    Localiza a POSIÇÃO (índice) de um registro dentro da lista carregada.

    As operações de alteração e exclusão não podem se contentar com uma cópia do
    registro: elas precisam saber em que posição da coleção ele reside, para
    substituí-lo ou removê-lo no lugar exato antes de a lista ser regravada em
    disco. Devolve None quando nenhum registro corresponde ao identificador —
    condição que as camadas superiores traduzem em 404 Not Found.
    """
    return next(
        (i for i, registro in enumerate(registros) if registro["id"] == identificador),
        None,
    )


def atualizar(colecao, identificador, campos, substituir=False):
    """
    Altera um registro existente e devolve a versão atualizada.

    substituir=True  -> semântica de PUT: o registro é integralmente trocado.
    substituir=False -> semântica de PATCH: apenas os campos enviados mudam.

    Em ambos os casos o 'id' é preservado: o identificador é atribuído pelo
    servidor e não pode ser alterado pelo cliente. Devolve None se o registro
    não existir.
    """
    with _lock:
        registros = _carregar(colecao)
        indice = _indice_por_id(registros, identificador)

        if indice is None:
            return None

        if substituir:
            registros[indice] = {**campos, "id": identificador}
        else:
            registros[indice].update(
                {chave: valor for chave, valor in campos.items() if chave != "id"}
            )

        _gravar(colecao, registros)
        return registros[indice]


def remover(colecao, identificador):
    """
    Exclui um registro pela posição localizada.

    Devolve True quando a exclusão ocorreu e False quando o identificador não
    corresponde a nenhum registro — distinção que permite ao controlador
    responder 204 No Content ou 404 Not Found, em vez de tratar os dois
    desfechos como sucesso.
    """
    with _lock:
        registros = _carregar(colecao)
        indice = _indice_por_id(registros, identificador)

        if indice is None:
            return False

        registros.pop(indice)
        _gravar(colecao, registros)
        return True
