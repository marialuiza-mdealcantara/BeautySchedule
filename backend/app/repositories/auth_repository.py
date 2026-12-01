"""Persistência de credenciais, sessões e tentativas de login."""

from __future__ import annotations

from typing import Any

from backend.app.database import DatabaseConnection


class AuthRepository:
    def __init__(self, db: DatabaseConnection) -> None:
        self.db = db

    # Usuários ---------------------------------------------------------------
    def listar_ativos_por_email(self, email: str) -> list[dict[str, Any]]:
        return self.db.fetch_all(
            """
            SELECT u.id, u.salao_id, u.nome, u.email, u.perfil, u.senha_hash
            FROM usuarios u
            INNER JOIN saloes s ON s.id = u.salao_id
            WHERE LOWER(u.email) = %s AND u.ativo = 1 AND s.ativo = 1
            """,
            (email,),
        )

    def obter_usuario(self, salao_id: int, email: str) -> dict[str, Any] | None:
        return self.db.fetch_one(
            "SELECT id, perfil FROM usuarios WHERE salao_id = %s AND LOWER(email) = %s",
            (salao_id, email),
        )

    def definir_senha(self, usuario_id: int, senha_hash: str, perfil: str) -> None:
        self.db.execute(
            "UPDATE usuarios SET senha_hash = %s, perfil = %s WHERE id = %s",
            (senha_hash, perfil, usuario_id),
        )

    # Sessões ----------------------------------------------------------------
    def criar_sessao(
        self,
        token_hash: str,
        usuario_id: int,
        salao_id: int,
        csrf_token: str,
        agora: int,
        expira_em: int,
    ) -> None:
        self.db.execute(
            """
            INSERT INTO sessoes (
                token_hash, usuario_id, salao_id, csrf_token, ultimo_acesso, expira_em
            ) VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (token_hash, usuario_id, salao_id, csrf_token, agora, expira_em),
        )

    def obter_sessao(self, token_hash: str) -> dict[str, Any] | None:
        """Retorna a sessão apenas se o usuário e o salão continuarem ativos."""
        return self.db.fetch_one(
            """
            SELECT se.usuario_id, se.salao_id, se.csrf_token, se.ultimo_acesso,
                   se.expira_em, u.nome, u.email, u.perfil
            FROM sessoes se
            INNER JOIN usuarios u
                ON u.id = se.usuario_id AND u.salao_id = se.salao_id
            INNER JOIN saloes s ON s.id = se.salao_id
            WHERE se.token_hash = %s AND u.ativo = 1 AND s.ativo = 1
            """,
            (token_hash,),
        )

    def registrar_acesso(self, token_hash: str, agora: int) -> None:
        self.db.execute(
            "UPDATE sessoes SET ultimo_acesso = %s WHERE token_hash = %s",
            (agora, token_hash),
        )

    def excluir_sessao(self, token_hash: str) -> None:
        self.db.execute("DELETE FROM sessoes WHERE token_hash = %s", (token_hash,))

    def excluir_sessoes_do_usuario(self, usuario_id: int) -> None:
        self.db.execute("DELETE FROM sessoes WHERE usuario_id = %s", (usuario_id,))

    def excluir_sessoes_expiradas(self, agora: int) -> None:
        self.db.execute("DELETE FROM sessoes WHERE expira_em <= %s", (agora,))

    # Tentativas de login ----------------------------------------------------
    def registrar_tentativa(self, chave: str, agora: int, janela: int) -> int:
        """Conta a tentativa antes de conferir a senha e devolve o total na janela."""
        self.db.execute(
            "DELETE FROM tentativas_login WHERE inicio <= %s", (agora - janela,)
        )
        ignorar = "INSERT IGNORE" if self.db.engine == "mysql" else "INSERT OR IGNORE"
        self.db.execute(
            f"{ignorar} INTO tentativas_login (chave, total, inicio) VALUES (%s, 0, %s)",
            (chave, agora),
        )
        self.db.execute(
            "UPDATE tentativas_login SET total = total + 1 WHERE chave = %s", (chave,)
        )
        row = self.db.fetch_one(
            "SELECT total FROM tentativas_login WHERE chave = %s", (chave,)
        )
        return int(row["total"]) if row else 1

    def limpar_tentativas(self, chave: str) -> None:
        self.db.execute("DELETE FROM tentativas_login WHERE chave = %s", (chave,))
