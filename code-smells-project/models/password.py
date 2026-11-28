import hashlib
import hmac
import secrets

_ALGORITMO = "pbkdf2_sha256"
ITERACOES = 600_000


def hash_senha(senha):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt.encode(), ITERACOES).hex()
    return f"{_ALGORITMO}${ITERACOES}${salt}${digest}"


def esta_com_hash(armazenada):
    return bool(armazenada) and armazenada.startswith(_ALGORITMO + "$")


def verificar_senha(senha, armazenada):
    if not armazenada:
        return False
    if not esta_com_hash(armazenada):
        # Registros legados em texto puro: comparação em tempo constante, migrados no login.
        return hmac.compare_digest(senha.encode(), armazenada.encode())
    _, iteracoes, salt, esperado = armazenada.split("$")
    candidato = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt.encode(), int(iteracoes)).hex()
    return hmac.compare_digest(candidato, esperado)
