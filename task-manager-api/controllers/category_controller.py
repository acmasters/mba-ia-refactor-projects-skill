import re

from controllers.errors import ApiError
from models.category import Category
from models.constants import COLOR_PATTERN, DEFAULT_COLOR
from utils.pagination import parse_pagination


def _pagination(args):
    try:
        return parse_pagination(args)
    except ValueError as error:
        raise ApiError(str(error)) from None


def _text(value, label):
    if not isinstance(value, str):
        raise ApiError(f'{label} inválido')
    return value


def _color(value):
    if not isinstance(value, str) or not re.match(COLOR_PATTERN, value):
        raise ApiError('Cor inválida. Use o formato #RRGGBB')
    return value


class CategoryController:
    def __init__(self, categories):
        self._categories = categories

    def list(self, args):
        result = []
        for category, task_count in self._categories.list_with_task_counts(_pagination(args)):
            data = category.to_dict()
            data['task_count'] = task_count
            result.append(data)
        return result, 200

    def create(self, data):
        if not data or not isinstance(data, dict):
            raise ApiError('Dados inválidos')
        name = data.get('name')
        if not name:
            raise ApiError('Nome é obrigatório')

        category = Category(
            name=_text(name, 'Nome'),
            description=_text(data.get('description', ''), 'Descrição'),
            color=_color(data.get('color', DEFAULT_COLOR)),
        )
        self._categories.add(category)
        return category.to_dict(), 201

    def update(self, category_id, data):
        category = self._find(category_id)
        if not data or not isinstance(data, dict):
            raise ApiError('Dados inválidos')

        if 'name' in data:
            if not data['name']:
                raise ApiError('Nome é obrigatório')
            category.name = _text(data['name'], 'Nome')
        if 'description' in data:
            category.description = _text(data['description'], 'Descrição')
        if 'color' in data:
            category.color = _color(data['color'])

        self._categories.commit()
        return category.to_dict(), 200

    def delete(self, category_id):
        self._categories.delete(self._find(category_id))
        return {'message': 'Categoria deletada'}, 200

    def _find(self, category_id):
        category = self._categories.get(category_id)
        if not category:
            raise ApiError('Categoria não encontrada', 404)
        return category
