"""Comando administrativo para definir a senha e o perfil de um usuário.

Uso:
    python -m backend.app.gerenciar definir-senha --salao 1 --email camila@studiobelle.com.br
"""

from __future__ import annotations

import argparse
import getpass
import sys

from backend.app.database import get_db_connection
from backend.app.repositories.auth_repository import AuthRepository
from backend.app.security import gerar_hash_senha

TAMANHO_MINIMO = 10


def definir_senha(salao_id: int, email: str, senha: str, perfil: str | None = None) -> None:
    if not TAMANHO_MINIMO <= len(senha) <= 128:
        raise ValueError(f"A senha deve ter de {TAMANHO_MINIMO} a 128 caracteres.")
    with get_db_connection() as db:
        repo = AuthRepository(db)
        usuario = repo.obter_usuario(salao_id, email.strip().lower())
        if not usuario:
            raise ValueError("Usuário não encontrado neste salão.")
        repo.definir_senha(usuario["id"], gerar_hash_senha(senha), perfil or usuario["perfil"])
        repo.excluir_sessoes_do_usuario(usuario["id"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Administração do BeautySchedule")
    comandos = parser.add_subparsers(dest="comando", required=True)
    cmd = comandos.add_parser("definir-senha", help="Define a senha de um usuário existente")
    cmd.add_argument("--salao", type=int, required=True)
    cmd.add_argument("--email", required=True)
    cmd.add_argument("--perfil", choices=["GESTOR", "ATENDENTE"])
    args = parser.parse_args()

    senha = getpass.getpass("Nova senha: ")
    if senha != getpass.getpass("Repita a senha: "):
        sys.exit("As senhas não conferem.")
    try:
        definir_senha(args.salao, args.email, senha, args.perfil)
    except ValueError as exc:
        sys.exit(str(exc))
    print("Senha definida. As sessões anteriores deste usuário foram encerradas.")


if __name__ == "__main__":
    main()
