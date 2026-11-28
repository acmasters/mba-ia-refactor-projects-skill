import os
import secrets
from dataclasses import dataclass

_TRUTHY = {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    secret_key: str
    debug: bool
    host: str
    port: int
    db_path: str
    environment: str
    version: str
    admin_token: str


def load_settings(env=None):
    env = os.environ if env is None else env
    return Settings(
        # Sem SECRET_KEY configurada, usa uma chave aleatória válida só para este processo.
        secret_key=env.get("SECRET_KEY") or secrets.token_hex(32),
        debug=env.get("FLASK_DEBUG", "").lower() in _TRUTHY,
        host=env.get("HOST", "127.0.0.1"),
        port=int(env.get("PORT", "5000")),
        db_path=env.get("DB_PATH", "loja.db"),
        environment=env.get("APP_ENV", "development"),
        version=env.get("APP_VERSION", "1.0.0"),
        admin_token=env.get("ADMIN_TOKEN", ""),
    )
