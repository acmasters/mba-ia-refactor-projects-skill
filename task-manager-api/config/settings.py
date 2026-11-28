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
    database_uri: str
    token_max_age: int
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str


def load_settings(env=None):
    env = os.environ if env is None else env
    return Settings(
        # Sem SECRET_KEY configurada, usa uma chave aleatória válida só para este processo
        # (os tokens emitidos deixam de valer quando o processo reinicia).
        secret_key=env.get("SECRET_KEY") or secrets.token_hex(32),
        debug=env.get("FLASK_DEBUG", "").lower() in _TRUTHY,
        host=env.get("HOST", "127.0.0.1"),
        port=int(env.get("PORT", "5000")),
        database_uri=env.get("DATABASE_URI", "sqlite:///tasks.db"),
        token_max_age=int(env.get("TOKEN_MAX_AGE", "86400")),
        smtp_host=env.get("SMTP_HOST", "smtp.gmail.com"),
        smtp_port=int(env.get("SMTP_PORT", "587")),
        smtp_user=env.get("SMTP_USER", ""),
        smtp_password=env.get("SMTP_PASSWORD", ""),
    )
