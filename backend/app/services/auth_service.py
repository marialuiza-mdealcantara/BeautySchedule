"""Regras de autenticação e gerenciamento de sessão."""

from __future__ import annotations

import time
from typing import Any

from backend.app.config import Settings
from backend.app.database import DatabaseConnection
from backend.app.exceptions import AuthenticationError, TooManyAttemptsError
from backend.app.repositories.auth_repository import AuthRepository
from backend.app.security import gerar_hash_senha, gerar_token, hash_token, verificar_senha

MAX_TENTATIVAS = 5
JANELA_TENTATIVAS_SEGUNDOS = 15 * 60

# Usado quando o e-mail não existe, para o tempo de resposta ser parecido.
_HASH_FICTICIO = gerar_hash_senha(gerar_token())


class AuthService:
    def __init__(self, db: DatabaseConnection, settings: Settings) -> None:
        self.repo = AuthRepository(db)
        self.settings = settings

    def login(self, email: str, senha: str, origem: str) -> tuple[str, dict[str, Any]]:
        """Confere as credenciais e cria uma sessão. Retorna (token, sessão)."""
        email = email.strip().lower()
        agora = int(time.time())
        chave = hash_token(f"{email}|{origem}")

        total = self.repo.registrar_tentativa(chave, agora, JANELA_TENTATIVAS_SEGUNDOS)
        if total > MAX_TENTATIVAS:
            raise TooManyAttemptsError(
                "Muitas tentativas de login. Aguarde 15 minutos e tente novamente."
            )

        candidatos = self.repo.listar_ativos_por_email(email)
        if not candidatos:
            verificar_senha(senha, _HASH_FICTICIO)
        validos = [u for u in candidatos if verificar_senha(senha, u["senha_hash"])]
        # O mesmo e-mail pode existir em mais de um salão: só entra se não houver dúvida.
        if len(validos) != 1:
            raise AuthenticationError("E-mail ou senha inválidos.")

        usuario = validos[0]
        self.repo.limpar_tentativas(chave)
        self.repo.excluir_sessoes_expiradas(agora)

        token = gerar_token()
        self.repo.criar_sessao(
            token_hash=hash_token(token),
            usuario_id=usuario["id"],
            salao_id=usuario["salao_id"],
            csrf_token=gerar_token(),
            agora=agora,
            expira_em=agora + self.settings.session_max_minutes * 60,
        )
        sessao = self.repo.obter_sessao(hash_token(token))
        assert sessao is not None
        return token, sessao

    def validar_sessao(self, token: str | None) -> dict[str, Any]:
        if not token:
            raise AuthenticationError("Faça login para continuar.")
        chave = hash_token(token)
        sessao = self.repo.obter_sessao(chave)
        agora = int(time.time())
        if sessao is None:
            raise AuthenticationError("Sessão inválida. Faça login novamente.")

        inativa = agora - sessao["ultimo_acesso"] >= self.settings.session_idle_minutes * 60
        if inativa or agora >= sessao["expira_em"]:
            self.repo.excluir_sessao(chave)
            raise AuthenticationError("Sessão expirada. Faça login novamente.")

        self.repo.registrar_acesso(chave, agora)
        return sessao

    def logout(self, token: str) -> None:
        self.repo.excluir_sessao(hash_token(token))
