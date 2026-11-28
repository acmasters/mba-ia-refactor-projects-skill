from flask import Blueprint, request

from routes.responses import respond


def create_blueprint(tasks):
    bp = Blueprint('tasks', __name__)

    @bp.get('/tasks')
    def get_tasks():
        return respond(tasks.list(request.args))

    @bp.get('/tasks/<int:task_id>')
    def get_task(task_id):
        return respond(tasks.get(task_id))

    @bp.post('/tasks')
    def create_task():
        return respond(tasks.create(request.get_json(silent=True)))

    @bp.put('/tasks/<int:task_id>')
    def update_task(task_id):
        return respond(tasks.update(task_id, request.get_json(silent=True)))

    @bp.delete('/tasks/<int:task_id>')
    def delete_task(task_id):
        return respond(tasks.delete(task_id))

    @bp.get('/tasks/search')
    def search_tasks():
        return respond(tasks.search(request.args))

    @bp.get('/tasks/stats')
    def task_stats():
        return respond(tasks.stats())

    return bp
