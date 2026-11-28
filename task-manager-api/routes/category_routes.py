from flask import Blueprint, request

from routes.responses import respond


def create_blueprint(categories):
    bp = Blueprint('categories', __name__)

    @bp.get('/categories')
    def get_categories():
        return respond(categories.list(request.args))

    @bp.post('/categories')
    def create_category():
        return respond(categories.create(request.get_json(silent=True)))

    @bp.put('/categories/<int:cat_id>')
    def update_category(cat_id):
        return respond(categories.update(cat_id, request.get_json(silent=True)))

    @bp.delete('/categories/<int:cat_id>')
    def delete_category(cat_id):
        return respond(categories.delete(cat_id))

    return bp
