"""Rotas de login, logout e consulta da sessão atual."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field

from backend.app.config import Settings, get_settings
from backend.app.database import DatabaseConnection, get_db
from backend.app.dependencies import COOKIE_SESSAO, TenantContext, get_tenant_context
from backend.app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["Autenticação"])


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=3, max_length=120)
    senha: str = Field(..., min_length=1, max_length=128)


def _resposta_sessao(dados: dict[str, Any]) -> dict[str, Any]:
    campos = ("usuario_id", "salao_id", "nome", "email", "perfil", "csrf_token")
    return {campo: dados[campo] for campo in campos}


@router.post("/login", summary="Autentica o usuário e cria a sessão")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: DatabaseConnection = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    service = AuthService(db, settings)
    anterior = request.cookies.get(COOKIE_SESSAO)
    origem = request.client.host if request.client else "desconhecida"
    token, sessao = service.login(payload.email, payload.senha, origem)
    if anterior:
        service.logout(anterior)
    response.set_cookie(
        COOKIE_SESSAO,
        token,
        max_age=settings.session_max_minutes * 60,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="strict",
        path="/",
    )
    return _resposta_sessao(sessao)


@router.get("/me", summary="Retorna o usuário da sessão atual")
def usuario_atual(tenant: TenantContext = Depends(get_tenant_context)) -> dict[str, Any]:
    return _resposta_sessao(
        {campo: getattr(tenant, campo) for campo in tenant.__dataclass_fields__}
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Encerra a sessão")
def logout(
    request: Request,
    response: Response,
    _tenant: TenantContext = Depends(get_tenant_context),
    db: DatabaseConnection = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> None:
    AuthService(db, settings).logout(request.cookies[COOKIE_SESSAO])
    response.delete_cookie(
        COOKIE_SESSAO,
        path="/",
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="strict",
    )
