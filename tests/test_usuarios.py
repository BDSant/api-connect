"""Testes automatizados das rotas de usuários e do envelope de resposta."""

from app import create_app

CHAVES_ENVELOPE = {"sucesso", "dados", "erros"}


def cliente():
    return create_app("testing").test_client()


# --------------------------- envelope determinístico ---------------------------
def test_envelope_identico_em_sucesso_e_em_falha():
    ok = cliente().get("/api/usuarios")
    falha = cliente().get("/api/usuarios/999")

    assert set(ok.get_json()) == CHAVES_ENVELOPE
    assert set(falha.get_json()) == CHAVES_ENVELOPE
    assert ok.get_json()["sucesso"] is True and ok.get_json()["erros"] == []
    assert falha.get_json()["sucesso"] is False and falha.get_json()["dados"] is None


# --------------------------------- listagem ------------------------------------
def test_listar_retorna_200_e_array_em_dados():
    resposta = cliente().get("/api/usuarios")
    assert resposta.status_code == 200
    assert isinstance(resposta.get_json()["dados"], list)


def test_filtro_sem_resultado_retorna_200_e_array_vazio():
    resposta = cliente().get("/api/usuarios?cargo=Inexistente")
    assert resposta.status_code == 200
    assert resposta.get_json()["dados"] == []


def test_obter_usuario_existente_retorna_200():
    resposta = cliente().get("/api/usuarios/1")
    assert resposta.status_code == 200
    assert resposta.get_json()["dados"]["id"] == 1


def test_usuario_inexistente_retorna_404():
    resposta = cliente().get("/api/usuarios/999")
    assert resposta.status_code == 404


def test_identificador_nao_numerico_retorna_404_em_json():
    resposta = cliente().get("/api/usuarios/abc")
    assert resposta.status_code == 404
    assert resposta.is_json


# --------------------------------- validação -----------------------------------
def test_criar_sem_campo_obrigatorio_retorna_400_apontando_o_campo():
    resposta = cliente().post("/api/usuarios", json={"nome": "Sem email"})
    assert resposta.status_code == 400
    assert resposta.get_json()["erros"][0]["campo"] == "email"


def test_criar_com_email_invalido_retorna_400():
    resposta = cliente().post(
        "/api/usuarios", json={"nome": "Nome Valido", "email": "nao-e-email"}
    )
    assert resposta.status_code == 400


def test_criar_acumula_multiplos_erros_em_uma_unica_resposta():
    resposta = cliente().post("/api/usuarios", json={"nome": "ab", "email": "x"})
    assert resposta.status_code == 400
    assert len(resposta.get_json()["erros"]) == 2


def test_criar_com_email_duplicado_retorna_409():
    resposta = cliente().post(
        "/api/usuarios", json={"nome": "Outra Ana", "email": "ana@connect.dev"}
    )
    assert resposta.status_code == 409


# ------------------------------ atualização/remoção ----------------------------
def test_put_em_id_inexistente_retorna_404():
    resposta = cliente().put(
        "/api/usuarios/999", json={"nome": "Nome X", "email": "x@connect.dev"}
    )
    assert resposta.status_code == 404


def test_put_sem_campo_obrigatorio_retorna_400():
    resposta = cliente().put("/api/usuarios/1", json={"nome": "So nome"})
    assert resposta.status_code == 400


def test_patch_em_id_inexistente_retorna_404():
    resposta = cliente().patch("/api/usuarios/999", json={"cargo": "X"})
    assert resposta.status_code == 404


def test_delete_em_id_inexistente_retorna_404():
    resposta = cliente().delete("/api/usuarios/999")
    assert resposta.status_code == 404
