"""Testes de autenticação, gerenciamento de sessão e autorização."""

from __future__ import annotations

import os
import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend.app.gerenciar import definir_senha
from backend.app.main import app
from backend.tests.conftest import SENHA_TESTE, entrar

GESTORA = "camila@studiobelle.com.br"
ATENDENTE = "juliana@studiobelle.com.br"
GESTORA_SALAO_2 = "renata@espacolumiere.com.br"


def _sql(comando: str, params: tuple = ()) -> list:
    conn = sqlite3.connect(os.environ["SQLITE_PATH"])
    try:
        linhas = conn.execute(comando, params).fetchall()
        conn.commit()
        return linhas
    finally:
        conn.close()


@pytest.fixture()
def anonimo(client: TestClient) -> TestClient:
    """Cliente sem sessão, usando o banco temporário da fixture principal."""
    return TestClient(app)


@pytest.fixture()
def atendente(anonimo: TestClient) -> TestClient:
    definir_senha(1, ATENDENTE, SENHA_TESTE)
    entrar(anonimo, ATENDENTE)
    return anonimo


def test_todas_as_rotas_de_dados_exigem_login(anonimo: TestClient) -> None:
    publicas = {"/api/health", "/api/auth/login"}
    verificadas = 0
    for caminho, operacoes in app.openapi()["paths"].items():
        if caminho in publicas:
            continue
        url = caminho.replace("{cliente_id}", "1").replace("{servico_id}", "1")
        url = url.replace("{agendamento_id}", "1")
        for metodo in operacoes:
            resposta = anonimo.request(metodo.upper(), url, json={})
            assert resposta.status_code == 401, f"{metodo} {caminho}: {resposta.status_code}"
            verificadas += 1
    assert verificadas >= 25


@pytest.mark.parametrize(
    "email,senha",
    [(GESTORA, "senha-errada-123"), ("ninguem@exemplo.com", SENHA_TESTE), (ATENDENTE, SENHA_TESTE)],
)
def test_login_invalido(anonimo: TestClient, email: str, senha: str) -> None:
    """Inclui um usuário com o hash de demonstração, que nunca autentica."""
    resposta = anonimo.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resposta.status_code == 401
    assert resposta.json()["mensagem"] == "E-mail ou senha inválidos."
    assert "bs_session" not in resposta.cookies


def test_cookie_protegido_e_dados_armazenados(anonimo: TestClient) -> None:
    resposta = anonimo.post("/api/auth/login", json={"email": GESTORA, "senha": SENHA_TESTE})
    cookie = resposta.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert resposta.headers["cache-control"] == "no-store"
    assert "senha" not in resposta.text and "hash" not in resposta.text
    token = resposta.cookies["bs_session"]
    assert (token,) not in _sql("SELECT token_hash FROM sessoes")
    senha_hash = _sql("SELECT senha_hash FROM usuarios WHERE email = ?", (GESTORA,))[0][0]
    assert senha_hash.startswith("scrypt$") and SENHA_TESTE not in senha_hash


def test_cookie_secure_em_producao(anonimo: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SESSION_COOKIE_SECURE", raising=False)
    resposta = anonimo.post("/api/auth/login", json={"email": GESTORA, "senha": SENHA_TESTE})
    assert "secure" in resposta.headers["set-cookie"].lower()


def test_logout_invalida_a_sessao(client: TestClient) -> None:
    token = client.cookies["bs_session"]
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/logout").status_code == 204
    reutilizado = TestClient(app, cookies={"bs_session": token})
    assert reutilizado.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize(
    "alteracao",
    [
        "UPDATE sessoes SET ultimo_acesso = ultimo_acesso - 1801",
        "UPDATE sessoes SET expira_em = ultimo_acesso - 1",
    ],
)
def test_sessao_expirada(client: TestClient, alteracao: str) -> None:
    _sql(alteracao)
    resposta = client.get("/api/clientes")
    assert resposta.status_code == 401
    assert "expirada" in resposta.json()["mensagem"]
    assert _sql("SELECT COUNT(*) FROM sessoes")[0][0] == 0


def test_usuario_desativado_perde_o_acesso(client: TestClient) -> None:
    _sql("UPDATE usuarios SET ativo = 0 WHERE email = ?", (GESTORA,))
    assert client.get("/api/clientes").status_code == 401


def test_troca_de_senha_encerra_sessoes(client: TestClient) -> None:
    definir_senha(1, GESTORA, "outra-senha-de-teste")
    assert client.get("/api/clientes").status_code == 401


def test_escrita_exige_token_csrf(client: TestClient) -> None:
    novo = {"nome": "Cliente CSRF", "telefone": "(11) 98888-7777"}
    del client.headers["X-CSRF-Token"]
    assert client.post("/api/clientes", json=novo).status_code == 403
    client.headers["X-CSRF-Token"] = "token-falso"
    assert client.post("/api/clientes", json=novo).status_code == 403
    assert client.post("/api/auth/logout").status_code == 403


def test_bloqueio_apos_tentativas_repetidas(anonimo: TestClient) -> None:
    errada = {"email": GESTORA, "senha": "senha-errada-123"}
    for _ in range(5):
        assert anonimo.post("/api/auth/login", json=errada).status_code == 401
    certa = {"email": GESTORA, "senha": SENHA_TESTE}
    assert anonimo.post("/api/auth/login", json=certa).status_code == 429
    _sql("UPDATE tentativas_login SET inicio = inicio - 901")
    assert anonimo.post("/api/auth/login", json=certa).status_code == 200


@pytest.mark.parametrize(
    "metodo,url",
    [
        ("POST", "/api/servicos"),
        ("PUT", "/api/servicos/1"),
        ("PATCH", "/api/servicos/1/inativar"),
        ("PATCH", "/api/servicos/1/reativar"),
        ("GET", "/api/relatorios/resumo"),
    ],
)
def test_atendente_sem_permissao(atendente: TestClient, metodo: str, url: str) -> None:
    corpo = {"nome": "Serviço X", "duracao_minutos": 30, "preco": 10}
    assert atendente.request(metodo, url, json=corpo).status_code == 403


def test_atendente_opera_a_rotina(atendente: TestClient) -> None:
    for url in ("/api/clientes", "/api/servicos", "/api/agendamentos", "/api/salao"):
        assert atendente.get(url).status_code == 200
    novo = {"nome": "Cliente Nova", "telefone": "(11) 98888-7777"}
    assert atendente.post("/api/clientes", json=novo).status_code == 201
    agenda = atendente.get("/api/agenda?data=2026-11-09").json()
    assert agenda["resumo"]["faturamento_previsto_dia"] is None


def test_salao_vem_da_sessao(anonimo: TestClient) -> None:
    definir_senha(2, GESTORA_SALAO_2, SENHA_TESTE)
    assert entrar(anonimo, GESTORA_SALAO_2)["salao_id"] == 2
    clientes = anonimo.get("/api/clientes").json()
    assert {c["salao_id"] for c in clientes} == {2}
    assert anonimo.get("/api/clientes/1").status_code == 404
