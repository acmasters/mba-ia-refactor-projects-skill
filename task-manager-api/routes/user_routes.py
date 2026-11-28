from flask import Blueprint, g, request

from routes.responses import respond


def create_blueprint(users):
    bp = Blueprint('users', __name__)

    @bp.get('/users')
    def get_users():
        return respond(users.list(request.args))

    @bp.get('/users/<int:user_id>')
    def get_user(user_id):
        return respond(users.get(user_id))

    @bp.post('/users')
    def create_user():
        return respond(users.create(request.get_json(silent=True), g.current_user))

    @bp.put('/users/<int:user_id>')
    def update_user(user_id):
        return respond(users.update(user_id, request.get_json(silent=True), g.current_user))

    @bp.delete('/users/<int:user_id>')
    def delete_user(user_id):
        return respond(users.delete(user_id, g.current_user))

    @bp.get('/users/<int:user_id>/tasks')
    def get_user_tasks(user_id):
        return respond(users.tasks(user_id))

    @bp.post('/login')
    def login():
        return respond(users.login(request.get_json(silent=True)))

    return bp
