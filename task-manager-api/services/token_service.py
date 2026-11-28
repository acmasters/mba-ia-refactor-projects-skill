from itsdangerous import BadSignature, URLSafeTimedSerializer

_SALT = 'task-manager-auth'


class TokenService:
    """Emite e valida tokens assinados que carregam apenas o id do usuário."""

    def __init__(self, secret_key, max_age):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=_SALT)
        self._max_age = max_age

    def issue(self, user_id):
        return self._serializer.dumps({'uid': user_id})

    def verify(self, token):
        try:
            payload = self._serializer.loads(token, max_age=self._max_age)
        except BadSignature:
            return None
        user_id = payload.get('uid') if isinstance(payload, dict) else None
        return user_id if isinstance(user_id, int) else None
