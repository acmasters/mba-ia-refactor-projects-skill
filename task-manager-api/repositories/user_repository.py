from sqlalchemy import func, select

from database import db
from models.task import Task
from models.user import User
from utils.pagination import paginate


class UserRepository:
    def get(self, user_id):
        return db.session.get(User, user_id)

    def get_by_email(self, email):
        return db.session.scalar(select(User).where(User.email == email))

    def count(self):
        return db.session.scalar(select(func.count(User.id)))

    def list_all(self):
        return list(db.session.scalars(select(User).order_by(User.id)))

    def list_with_task_counts(self, pagination=None):
        statement = (
            select(User, func.count(Task.id))
            .outerjoin(Task, Task.user_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
        )
        return [(user, total) for user, total in db.session.execute(paginate(statement, pagination))]

    def add(self, user):
        db.session.add(user)
        db.session.commit()

    def commit(self):
        db.session.commit()

    def delete_with_tasks(self, user):
        for task in db.session.scalars(select(Task).where(Task.user_id == user.id)):
            db.session.delete(task)
        db.session.delete(user)
        db.session.commit()
