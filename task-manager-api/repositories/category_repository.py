from sqlalchemy import func, select

from database import db
from models.category import Category
from models.task import Task
from utils.pagination import paginate


class CategoryRepository:
    def get(self, category_id):
        return db.session.get(Category, category_id)

    def count(self):
        return db.session.scalar(select(func.count(Category.id)))

    def list_with_task_counts(self, pagination=None):
        statement = (
            select(Category, func.count(Task.id))
            .outerjoin(Task, Task.category_id == Category.id)
            .group_by(Category.id)
            .order_by(Category.id)
        )
        return [(category, total) for category, total in db.session.execute(paginate(statement, pagination))]

    def add(self, category):
        db.session.add(category)
        db.session.commit()

    def commit(self):
        db.session.commit()

    def delete(self, category):
        # O relacionamento do ORM zera category_id das tasks associadas.
        db.session.delete(category)
        db.session.commit()
