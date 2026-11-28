from flask import g, jsonify, request

# (método, caminho) acessíveis sem token.
PUBLIC_ENDPOINTS = {
    ('GET', '/'),
    ('GET', '/health'),
    ('POST', '/login'),
    ('POST', '/users'),
}
BEARER_PREFIX = 'Bearer '


def register_auth(app, tokens, users):
    @app.before_request
    def authenticate():
        g.current_user = None
        header = request.headers.get('Authorization', '')
        if header.startswith(BEARER_PREFIX):
            user_id = tokens.verify(header[len(BEARER_PREFIX):])
            user = users.get(user_id) if user_id is not None else None
            if user is not None and user.active:
                g.current_user = user

        if request.method == 'OPTIONS' or request.endpoint is None:
            return None
        if (request.method, request.path) in PUBLIC_ENDPOINTS:
            return None
        if g.current_user is None:
            return jsonify({'error': 'Autenticação necessária'}), 401
        return None
