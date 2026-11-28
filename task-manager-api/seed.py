"""Script para popular o banco com dados iniciais.

Recusa rodar em um banco que já tem dados; use --reset para apagar tudo antes de popular.
"""
import sys
from datetime import timedelta

from sqlalchemy import delete, func, select

from app import create_app
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.clock import utc_now

USERS = [
    ('João Silva', 'joao@email.com', '1234', 'admin'),
    ('Maria Santos', 'maria@email.com', 'abcd', 'user'),
    ('Pedro Oliveira', 'pedro@email.com', 'pass', 'manager'),
]

CATEGORIES = [
    ('Backend', 'Tarefas de backend', '#3498db'),
    ('Frontend', 'Tarefas de frontend', '#2ecc71'),
    ('DevOps', 'Tarefas de infraestrutura', '#e74c3c'),
    ('Bug', 'Correção de bugs', '#e67e22'),
]


def _tasks(users, categories, now):
    u1, u2, u3 = users
    c1, c2, c3, c4 = categories
    return [
        {'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT', 'status': 'pending', 'priority': 1, 'user_id': u1.id, 'category_id': c1.id, 'due_date': now - timedelta(days=3)},
        {'title': 'Criar tela de login', 'description': 'Tela de login responsiva', 'status': 'in_progress', 'priority': 2, 'user_id': u2.id, 'category_id': c2.id, 'due_date': now + timedelta(days=5)},
        {'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions', 'status': 'done', 'priority': 2, 'user_id': u3.id, 'category_id': c3.id, 'tags': 'devops,ci,github'},
        {'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais', 'status': 'pending', 'priority': 1, 'user_id': u1.id, 'category_id': c4.id, 'due_date': now - timedelta(days=1)},
        {'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros', 'status': 'pending', 'priority': 3, 'user_id': u1.id, 'category_id': c1.id, 'due_date': now + timedelta(days=10)},
        {'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%', 'status': 'pending', 'priority': 2, 'user_id': u2.id, 'category_id': c1.id},
        {'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática', 'status': 'cancelled', 'priority': 4, 'user_id': u3.id, 'category_id': c1.id},
        {'title': 'Refatorar models', 'description': 'Melhorar organização dos models', 'status': 'in_progress', 'priority': 3, 'user_id': u2.id, 'category_id': c1.id, 'tags': 'refactor,tech-debt'},
        {'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana', 'status': 'pending', 'priority': 4, 'user_id': u3.id, 'category_id': c3.id, 'due_date': now + timedelta(days=20)},
        {'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic', 'status': 'pending', 'priority': 3, 'user_id': u1.id, 'category_id': c1.id, 'tags': 'improvement,validation'},
    ]


def seed_data(reset=False):
    app = create_app()
    with app.app_context():
        has_data = any(db.session.scalar(select(model).limit(1)) for model in (Task, User, Category))
        if has_data and not reset:
            print("O banco já tem dados. Use --reset para apagar tudo e popular novamente.")
            return False

        if reset:
            for model in (Task, User, Category):
                db.session.execute(delete(model))
            db.session.commit()

        users = []
        for name, email, password, role in USERS:
            user = User(name=name, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            users.append(user)

        categories = []
        for name, description, color in CATEGORIES:
            category = Category(name=name, description=description, color=color)
            db.session.add(category)
            categories.append(category)
        db.session.commit()

        for task_data in _tasks(users, categories, utc_now()):
            db.session.add(Task(**task_data))
        db.session.commit()

        print("Seed concluído com sucesso!")
        for model, label in ((User, 'usuários'), (Category, 'categorias'), (Task, 'tasks')):
            print(f"  {db.session.scalar(select(func.count(model.id)))} {label}")
        return True


if __name__ == '__main__':
    seed_data(reset='--reset' in sys.argv[1:])
