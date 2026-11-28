from flask import Blueprint

from routes.responses import respond


def create_blueprint(reports):
    bp = Blueprint('reports', __name__)

    @bp.get('/reports/summary')
    def summary_report():
        return respond(reports.summary())

    @bp.get('/reports/user/<int:user_id>')
    def user_report(user_id):
        return respond(reports.user_report(user_id))

    return bp
