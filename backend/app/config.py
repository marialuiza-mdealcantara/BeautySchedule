"""Configurações centralizadas da aplicação BeautySchedule via variáveis de ambiente."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def _parse_cors_origins(raw_value: str) -> tuple[str, ...]:
    origins = [item.strip() for item in raw_value.split(",") if item.strip()]
    if not origins:
        return ("http://127.0.0.1:8000", "http://localhost:8000")
    return tuple(origins)


def _cookie_seguro() -> bool:
    """Sem configuração explícita, exige HTTPS fora de desenvolvimento e testes."""
    ambiente = os.getenv("APP_ENV", "development").lower()
    padrao = "false" if ambiente in ("development", "testing") else "true"
    valor = os.getenv("SESSION_COOKIE_SECURE", "").strip() or padrao
    return valor.lower() in ("1", "true", "yes")


@dataclass(slots=True)
class Settings:
    """Estrutura imutável de configuração carregada do ambiente."""

    app_env: str = os.getenv("APP_ENV", "development")
    app_host: str = os.getenv("APP_HOST", "0.0.0.0")
    app_port: int = int(os.getenv("APP_PORT", "8000"))
    app_debug: bool = os.getenv("APP_DEBUG", "true").lower() in ("1", "true", "yes")
    cors_origins: tuple[str, ...] = _parse_cors_origins(
        os.getenv("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000")
    )

    # Configuração do Banco de Dados
    # Suporta 'mysql' (para produção/VM Ubuntu com MySQL 8.4)
    # e 'sqlite' (padrão local/testes automatizados sem tocar na VM)
    db_engine: str = os.getenv("DB_ENGINE", "sqlite").lower()
    db_host: str = os.getenv("DB_HOST", "127.0.0.1")
    db_port: int = int(os.getenv("DB_PORT", "3306"))
    db_name: str = os.getenv("DB_NAME", "beauty_schedule")
    db_user: str = os.getenv("DB_USER", "beauty_user")
    db_password: str = os.getenv("DB_PASSWORD", "")
    sqlite_path: str = os.getenv(
        "SQLITE_PATH", str(BASE_DIR / "backend" / "beauty_schedule_local.db")
    )

    # Sessão: expiração por inatividade, duração máxima e cookie somente via HTTPS
    session_idle_minutes: int = 30
    session_max_minutes: int = 480
    session_cookie_secure: bool = False


def get_settings() -> Settings:
    """Retorna uma instância atualizada das configurações."""
    return Settings(
        app_env=os.getenv("APP_ENV", "development"),
        app_host=os.getenv("APP_HOST", "0.0.0.0"),
        app_port=int(os.getenv("APP_PORT", "8000")),
        app_debug=os.getenv("APP_DEBUG", "true").lower() in ("1", "true", "yes"),
        cors_origins=_parse_cors_origins(
            os.getenv("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000")
        ),
        db_engine=os.getenv("DB_ENGINE", "sqlite").lower(),
        db_host=os.getenv("DB_HOST", "127.0.0.1"),
        db_port=int(os.getenv("DB_PORT", "3306")),
        db_name=os.getenv("DB_NAME", "beauty_schedule"),
        db_user=os.getenv("DB_USER", "beauty_user"),
        db_password=os.getenv("DB_PASSWORD", ""),
        sqlite_path=os.getenv(
            "SQLITE_PATH", str(BASE_DIR / "backend" / "beauty_schedule_local.db")
        ),
        session_idle_minutes=int(os.getenv("SESSION_IDLE_MINUTES", "30")),
        session_max_minutes=int(os.getenv("SESSION_MAX_MINUTES", "480")),
        session_cookie_secure=_cookie_seguro(),
    )
