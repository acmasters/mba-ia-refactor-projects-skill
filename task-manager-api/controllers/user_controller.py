import logging
import re

from controllers.errors import ApiError
from models.constants import DEFAULT_ROLE, EMAIL_PATTERN, MIN_PASSWORD_LENGTH, USER_ROLES
from models.user import User
from utils.pagination import parse_pagination

logger = logging.getLogger(__name__)


def _pagination(args):
    try:
        return parse_pagination(args)
    except ValueError as error:
        raise ApiError(str(error)) from None


def _valid_email(email):
    return isinstance(email, str) and re.match(EMAIL_PATTERN, email) is not None


def _is_admin(user):
    return user is not None and user.is_admin()


class UserController:
    def __init__(self, users, tasks, tokens):
        self._users = users
        self._tasks = tasks
        self._tokens = tokens

    def list(self, args):
        result = []
        for user, task_count in self._users.list_with_task_counts(_pagination(args)):
            data = user.to_dict()
            data['task_count'] = task_count
            result.append(data)
        return result, 200

    def get(self, user_id):
        user = self._find(user_id)
        data = user.to_dict()
        data['tasks'] = [task.to_dict() for task in self._tasks.list_by_user(user_id)]
        return data, 200

    def create(self, data, current_user):
        if not data or not isinstance(data, dict):
            raise ApiError('Dados inválidos')
        name, email = data.get('name'), data.get('email')
        password, role = data.get('password'), data.get('role', DEFAULT_ROLE)

        if not name:
            raise ApiError('Nome é obrigatório')
        if not email:
            raise ApiError('Email é obrigatório')
        if not password:
            raise ApiError('Senha é obrigatória')
        if not isinstance(name, str) or not isinstance(password, str):
            raise ApiError('Dados inválidos')
        if not _valid_email(email):
            raise ApiError('Email inválido')
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ApiError(f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
        if self._users.get_by_email(email):
            raise ApiError('Email já cadastrado', 409)
        if role not in USER_ROLES:
            raise ApiError('Role inválido')
        if role != DEFAULT_ROLE and not _is_admin(current_user):
            raise ApiError('Apenas administradores podem definir role', 403)

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        self._users.add(user)
        logger.info('Usuário criado: %s - %s', user.id, user.name)
        return user.to_dict(), 201

    def update(self, user_id, data, current_user):
        user = self._find(user_id)
        self._ensure_self_or_admin(user, current_user)
        if not data or not isinstance(data, dict):
            raise ApiError('Dados inválidos')

        if 'name' in data:
            if not isinstance(data['name'], str) or not data['name']:
                raise ApiError('Nome inválido')
            user.name = data['name']
        if 'email' in data:
            if not _valid_email(data['email']):
                raise ApiError('Email inválido')
            existing = self._users.get_by_email(data['email'])
            if existing and existing.id != user_id:
                raise ApiError('Email já cadastrado', 409)
            user.email = data['email']
        if 'password' in data:
            if not isinstance(data['password'], str) or len(data['password']) < MIN_PASSWORD_LENGTH:
                raise ApiError('Senha muito curta')
            user.set_password(data['password'])
        if 'role' in data:
            if data['role'] not in USER_ROLES:
                raise ApiError('Role inválido')
            self._ensure_admin(current_user)
            user.role = data['role']
        if 'active' in data:
            if not isinstance(data['active'], bool):
                raise ApiError('Valor inválido para active')
            self._ensure_admin(current_user)
            user.active = data['active']

        self._users.commit()
        return user.to_dict(), 200

    def delete(self, user_id, current_user):
        user = self._find(user_id)
        self._ensure_self_or_admin(user, current_user)
        self._users.delete_with_tasks(user)
        logger.info('Usuário deletado: %s', user_id)
        return {'message': 'Usuário deletado com sucesso'}, 200

    def tasks(self, user_id):
        self._find(user_id)
        result = []
        for task in self._tasks.list_by_user(user_id):
            result.append({
                'id': task.id,
                'title': task.title,
                'description': task.description,
                'status': task.status,
                'priority': task.priority,
                'created_at': str(task.created_at),
                'due_date': str(task.due_date) if task.due_date else None,
                'overdue': task.is_overdue(),
            })
        return result, 200

    def login(self, data):
        if not data or not isinstance(data, dict):
            raise ApiError('Dados inválidos')
        email, password = data.get('email'), data.get('password')
        if not email or not password:
            raise ApiError('Email e senha são obrigatórios')
        if not isinstance(email, str) or not isinstance(password, str):
            raise ApiError('Credenciais inválidas', 401)

        user = self._users.get_by_email(email)
        if not user or not user.check_password(password):
            raise ApiError('Credenciais inválidas', 401)
        if not user.active:
            raise ApiError('Usuário inativo', 403)

        if user.uses_legacy_hash():
            user.set_password(password)
            self._users.commit()
        return {
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': self._tokens.issue(user.id),
        }, 200

    def _find(self, user_id):
        user = self._users.get(user_id)
        if not user:
            raise ApiError('Usuário não encontrado', 404)
        return user

    @staticmethod
    def _ensure_admin(current_user):
        if not _is_admin(current_user):
            raise ApiError('Apenas administradores podem executar esta ação', 403)

    @staticmethod
    def _ensure_self_or_admin(user, current_user):
        if current_user is None or (current_user.id != user.id and not current_user.is_admin()):
            raise ApiError('Acesso negado', 403)
