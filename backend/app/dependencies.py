"""Dependências de autenticação, autorização e isolamento SaaS (Multi-Tenant).

Regra arquitetural crítica:
O `salao_id` NUNCA é lido de payloads ou parâmetros enviados pelo frontend.
Ele vem da sessão do usuário autenticado, guardada no servidor.
"""

from __future__ import annotations

import hmac
from dataclasses import dataclass

from fastapi import Depends, Request

from backend.app.config import Settings, get_settings
from backend.app.database import DatabaseConnection, get_db
from backend.app.exceptions import PermissionDeniedError
from backend.app.services.auth_service import AuthService

COOKIE_SESSAO = "bs_session"
CABECALHO_CSRF = "X-CSRF-Token"
PERFIL_GESTOR = "GESTOR"
_METODOS_SEGUROS = {"GET", "HEAD", "OPTIONS"}


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Contexto imutável do salão e do usuário autenticado."""

    salao_id: int
    usuario_id: int
    perfil: str
    nome: str
    email: str
    csrf_token: str

    @property
    def is_gestor(self) -> bool:
        return self.perfil == PERFIL_GESTOR


def get_tenant_context(
    request: Request,
    db: DatabaseConnection = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TenantContext:
    """Exige sessão válida e, em operações de escrita, o token CSRF."""
    sessao = AuthService(db, settings).validar_sessao(request.cookies.get(COOKIE_SESSAO))
    if request.method not in _METODOS_SEGUROS:
        enviado = request.headers.get(CABECALHO_CSRF, "")
        if not hmac.compare_digest(enviado.encode(), sessao["csrf_token"].encode()):
            raise PermissionDeniedError("Token CSRF ausente ou inválido.")
    return TenantContext(
        salao_id=sessao["salao_id"],
        usuario_id=sessao["usuario_id"],
        perfil=sessao["perfil"],
        nome=sessao["nome"],
        email=sessao["email"],
        csrf_token=sessao["csrf_token"],
    )


def exigir_gestor(tenant: TenantContext = Depends(get_tenant_context)) -> TenantContext:
    """Autorização: libera somente o perfil Gestor."""
    if not tenant.is_gestor:
        raise PermissionDeniedError("Seu perfil não tem permissão para esta ação.")
    return tenant
