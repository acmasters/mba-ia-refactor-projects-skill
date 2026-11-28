import logging

from controllers.errors import ApiError
from controllers.task_payload import parse_task_fields
from models.task import Task
from utils.clock import utc_now
from utils.pagination import parse_pagination

logger = logging.getLogger(__name__)


def _pagination(args):
    try:
        return parse_pagination(args)
    except ValueError as error:
        raise ApiError(str(error)) from None


def _optional_int(args, key):
    raw = args.get(key, '')
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        raise ApiError(f'Parâmetro {key} inválido') from None


class TaskController:
    def __init__(self, tasks, users, categories):
        self._tasks = tasks
        self._users = users
        self._categories = categories

    def list(self, args):
        now = utc_now()
        result = []
        for task in self._tasks.list_with_relations(_pagination(args)):
            data = task.to_dict_with_overdue(now)
            data['user_name'] = task.user.name if task.user else None
            data['category_name'] = task.category.name if task.category else None
            result.append(data)
        return result, 200

    def get(self, task_id):
        return self._find(task_id).to_dict_with_overdue(), 200

    def create(self, data):
        if not data or not isinstance(data, dict):
            raise ApiError('Dados inválidos')
        fields = parse_task_fields(data, partial=False)
        self._ensure_references(fields)
        task = Task(**fields)
        self._tasks.add(task)
        logger.info('Task criada: %s - %s', task.id, task.title)
        return task.to_dict(), 201

    def update(self, task_id, data):
        task = self._find(task_id)
        if not data or not isinstance(data, dict):
            raise ApiError('Dados inválidos')
        fields = parse_task_fields(data, partial=True)
        self._ensure_references(fields)
        for name, value in fields.items():
            setattr(task, name, value)
        task.updated_at = utc_now()
        self._tasks.commit()
        logger.info('Task atualizada: %s', task.id)
        return task.to_dict(), 200

    def delete(self, task_id):
        self._tasks.delete(self._find(task_id))
        logger.info('Task deletada: %s', task_id)
        return {'message': 'Task deletada com sucesso'}, 200

    def search(self, args):
        tasks = self._tasks.search(
            query=args.get('q', ''),
            status=args.get('status', ''),
            priority=_optional_int(args, 'priority'),
            user_id=_optional_int(args, 'user_id'),
            pagination=_pagination(args),
        )
        return [task.to_dict() for task in tasks], 200

    def stats(self):
        total = self._tasks.count()
        by_status = self._tasks.count_by_status()
        done = by_status.get('done', 0)
        return {
            'total': total,
            'pending': by_status.get('pending', 0),
            'in_progress': by_status.get('in_progress', 0),
            'done': done,
            'cancelled': by_status.get('cancelled', 0),
            'overdue': self._tasks.count_overdue(utc_now()),
            'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
        }, 200

    def _find(self, task_id):
        task = self._tasks.get(task_id)
        if not task:
            raise ApiError('Task não encontrada', 404)
        return task

    def _ensure_references(self, fields):
        if fields.get('user_id') and not self._users.get(fields['user_id']):
            raise ApiError('Usuário não encontrado', 404)
        if fields.get('category_id') and not self._categories.get(fields['category_id']):
            raise ApiError('Categoria não encontrada', 404)
