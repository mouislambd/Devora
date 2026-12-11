"""Application configuration read from environment variables.

No real credentials are hard-coded.  Values come from process environment
variables (optionally loaded from a local ``.env`` file); see ``.env.example``.

Database configuration
----------------------
Either set ``DATABASE_URL`` (a full SQLAlchemy URL, e.g.
``postgresql+psycopg://user:password@host:5432/dbname``) **or** set the
individual ``POSTGRES_*`` variables.  ``DATABASE_URL`` wins when both are set.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import quote_plus

try:  # python-dotenv is a convenience, not a hard requirement
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv optional
    pass


def _env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    return value


def _env_bool(name: str, default: bool = False) -> bool:
    raw = _env(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_csv(name: str) -> tuple[str, ...]:
    raw = _env(name, "") or ""
    return tuple(item.strip() for item in raw.split(",") if item.strip())


def _normalize_database_url(url: str) -> str:
    scheme, separator, rest = url.partition("://")
    if separator and scheme.lower() in {"postgres", "postgresql"}:
        return f"postgresql+psycopg://{rest}"
    return url


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings."""

    # Application
    app_name: str = "DEVORA"
    app_title: str = "DEVORA – Intelligent Resource & Asset Management System"
    app_version: str = "1.0.0"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    cors_origins: tuple[str, ...] = ()

    # Database
    database_url: str | None = None
    postgres_user: str = "devora"
    postgres_password: str = ""
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "devora"

    # Authentication (JWT)
    jwt_secret_key: str = ""
    access_token_expire_minutes: int = 60

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            app_name=_env("APP_NAME", "DEVORA") or "DEVORA",
            app_title=_env("APP_TITLE", cls.app_title) or cls.app_title,
            app_version=_env("APP_VERSION", "1.0.0") or "1.0.0",
            app_env=_env("APP_ENV", "development") or "development",
            debug=_env_bool("DEBUG", False),
            api_v1_prefix=_env("API_V1_PREFIX", "/api/v1") or "/api/v1",
            cors_origins=_env_csv("CORS_ORIGINS"),
            database_url=_env("DATABASE_URL"),
            postgres_user=_env("POSTGRES_USER", "devora") or "devora",
            postgres_password=os.environ.get("POSTGRES_PASSWORD", ""),
            postgres_host=_env("POSTGRES_HOST", "localhost") or "localhost",
            postgres_port=int(_env("POSTGRES_PORT", "5432") or "5432"),
            postgres_db=_env("POSTGRES_DB", "devora") or "devora",
            jwt_secret_key=_env("JWT_SECRET_KEY", "") or "",
            access_token_expire_minutes=int(_env("ACCESS_TOKEN_EXPIRE_MINUTES", "60") or "60"),
        )

    @property
    def sqlalchemy_database_url(self) -> str:
        """Full SQLAlchemy connection URL for PostgreSQL (psycopg driver)."""
        if self.database_url:
            return _normalize_database_url(self.database_url)

        user = quote_plus(self.postgres_user)
        password = f":{quote_plus(self.postgres_password)}" if self.postgres_password else ""
        host = self.postgres_host
        port = self.postgres_port
        database = quote_plus(self.postgres_db)
        return f"postgresql+psycopg://{user}{password}@{host}:{port}/{database}"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings built from the environment."""
    return Settings.from_env()
