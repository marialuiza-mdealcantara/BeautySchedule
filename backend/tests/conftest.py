"""Configuração de fixtures Pytest com banco de dados isolado por teste."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

import pytest
from fastapi.testclient import TestClient

from backend.app.database import init_sqlite_db
from backend.app.gerenciar import definir_senha
from backend.app.main import app

SENHA_TESTE = "senha-somente-para-testes"


def entrar(cliente: TestClient, email: str, senha: str = SENHA_TESTE) -> dict:
    """Faz login e configura o token CSRF no cliente de testes."""
    resposta = cliente.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resposta.status_code == 200, resposta.text
    cliente.headers["X-CSRF-Token"] = resposta.json()["csrf_token"]
    return resposta.json()


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    """Cria um banco SQLite temporário populado com os dados iniciais para cada teste."""
    test_db_file = tmp_path / "test_beauty_schedule.db"
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("DB_ENGINE", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(test_db_file))
    init_sqlite_db(str(test_db_file), seed=True)
    definir_senha(1, "camila@studiobelle.com.br", SENHA_TESTE)

    with TestClient(app) as test_client:
        entrar(test_client, "camila@studiobelle.com.br")
        yield test_client

    if test_db_file.exists():
        try:
            os.remove(test_db_file)
        except OSError:
            pass
