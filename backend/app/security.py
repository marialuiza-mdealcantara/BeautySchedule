"""Funções de segurança: hash de senhas e tokens de sessão."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

# Parâmetros do scrypt (função de derivação disponível na biblioteca padrão).
_N, _R, _P = 2**14, 8, 5
_MAXMEM = 64 * 1024 * 1024


def _scrypt(senha: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(
        senha.encode("utf-8"), salt=salt, n=n, r=r, p=p, maxmem=_MAXMEM, dklen=32
    )


def gerar_hash_senha(senha: str) -> str:
    salt = secrets.token_bytes(16)
    digest = _scrypt(senha, salt, _N, _R, _P)
    partes = (salt, digest)
    salt_b64, digest_b64 = (base64.b64encode(item).decode("ascii") for item in partes)
    return f"scrypt${_N}${_R}${_P}${salt_b64}${digest_b64}"


def verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        algoritmo, n, r, p, salt_b64, digest_b64 = senha_hash.split("$")
        if algoritmo != "scrypt":
            return False
        calculado = _scrypt(senha, base64.b64decode(salt_b64), int(n), int(r), int(p))
        return hmac.compare_digest(calculado, base64.b64decode(digest_b64))
    except ValueError:
        return False


def gerar_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(valor: str) -> str:
    """O banco guarda somente o SHA-256 do token de sessão."""
    return hashlib.sha256(valor.encode("utf-8")).hexdigest()
