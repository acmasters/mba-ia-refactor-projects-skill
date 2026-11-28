from datetime import datetime

from controllers.errors import ApiError
from models.constants import (
    DEFAULT_PRIORITY,
    MAX_PRIORITY,
    MIN_PRIORITY,
    TASK_STATUSES,
    TITLE_MAX_LENGTH,
    TITLE_MIN_LENGTH,
)

DATE_FORMAT = '%Y-%m-%d'


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _title(value, required):
    if required and not value:
        raise ApiError('Título é obrigatório')
    if not isinstance(value, str):
        raise ApiError('Título inválido')
    if len(value) < TITLE_MIN_LENGTH:
        raise ApiError('Título muito curto')
    if len(value) > TITLE_MAX_LENGTH:
        raise ApiError('Título muito longo')
    return value


def _description(value):
    if value is not None and not isinstance(value, str):
        raise ApiError('Descrição inválida')
    return value


def _status(value):
    if value not in TASK_STATUSES:
        raise ApiError('Status inválido')
    return value


def _priority(value):
    if not _is_int(value):
        raise ApiError('Prioridade inválida')
    if value < MIN_PRIORITY or value > MAX_PRIORITY:
        raise ApiError('Prioridade deve ser entre 1 e 5')
    return value


def _reference(value, label):
    if not value:
        return None
    if not _is_int(value):
        raise ApiError(f'{label} inválido')
    return value


def _due_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        raise ApiError('Formato de data inválido. Use YYYY-MM-DD') from None


def _tags(value):
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(tag, str) for tag in value):
        return ','.join(value)
    raise ApiError('Tags inválidas')


def parse_task_fields(data, partial):
    """Valida e normaliza o corpo de criação (partial=False) ou de atualização (partial=True)."""
    fields = {}

    def present(key):
        return key in data if partial else True

    if present('title'):
        fields['title'] = _title(data.get('title'), required=not partial)
    if present('description'):
        fields['description'] = _description(data.get('description', ''))
    if present('status'):
        fields['status'] = _status(data.get('status', 'pending'))
    if present('priority'):
        fields['priority'] = _priority(data.get('priority', DEFAULT_PRIORITY))
    if present('user_id'):
        fields['user_id'] = _reference(data.get('user_id'), 'user_id')
    if present('category_id'):
        fields['category_id'] = _reference(data.get('category_id'), 'category_id')
    if present('due_date'):
        fields['due_date'] = _due_date(data.get('due_date'))
    if present('tags'):
        fields['tags'] = _tags(data.get('tags'))
        if not partial and not fields['tags']:
            fields['tags'] = None
    return fields
