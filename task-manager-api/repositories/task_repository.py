from sqlalchemy import case, func, select
from sqlalchemy.orm import joinedload

from database import db
from models.constants import FINISHED_STATUSES
from models.task import Task
from utils.pagination import paginate


class TaskRepository:
    def get(self, task_id):
        return db.session.get(Task, task_id)

    def list_with_relations(self, pagination=None):
        statement = select(Task).options(joinedload(Task.user), joinedload(Task.category)).order_by(Task.id)
        return list(db.session.scalars(paginate(statement, pagination)).unique())

    def list_by_user(self, user_id):
        return list(db.session.scalars(select(Task).where(Task.user_id == user_id).order_by(Task.id)))

    def search(self, query='', status='', priority=None, user_id=None, pagination=None):
        statement = select(Task).order_by(Task.id)
        if query:
            statement = statement.where(
                db.or_(Task.title.like(f'%{query}%'), Task.description.like(f'%{query}%'))
            )
        if status:
            statement = statement.where(Task.status == status)
        if priority is not None:
            statement = statement.where(Task.priority == priority)
        if user_id is not None:
            statement = statement.where(Task.user_id == user_id)
        return list(db.session.scalars(paginate(statement, pagination)))

    def count(self):
        return db.session.scalar(select(func.count(Task.id)))

    def count_by_status(self):
        rows = db.session.execute(select(Task.status, func.count(Task.id)).group_by(Task.status))
        return {status: total for status, total in rows}

    def count_by_priority(self):
        rows = db.session.execute(select(Task.priority, func.count(Task.id)).group_by(Task.priority))
        return {priority: total for priority, total in rows}

    def _overdue_filter(self, now):
        return (Task.due_date.is_not(None), Task.due_date < now, Task.status.not_in(FINISHED_STATUSES))

    def count_overdue(self, now):
        return db.session.scalar(select(func.count(Task.id)).where(*self._overdue_filter(now)))

    def list_overdue(self, now):
        return list(db.session.scalars(select(Task).where(*self._overdue_filter(now)).order_by(Task.id)))

    def count_created_since(self, since):
        return db.session.scalar(select(func.count(Task.id)).where(Task.created_at >= since))

    def count_done_updated_since(self, since):
        return db.session.scalar(
            select(func.count(Task.id)).where(Task.status == 'done', Task.updated_at >= since)
        )

    def totals_by_user(self):
        """Retorna {user_id: (total, concluídas)} em uma única consulta."""
        done = func.sum(case((Task.status == 'done', 1), else_=0))
        rows = db.session.execute(
            select(Task.user_id, func.count(Task.id), done)
            .where(Task.user_id.is_not(None))
            .group_by(Task.user_id)
        )
        return {user_id: (total, int(completed or 0)) for user_id, total, completed in rows}

    def add(self, task):
        db.session.add(task)
        db.session.commit()

    def commit(self):
        db.session.commit()

    def delete(self, task):
        db.session.delete(task)
        db.session.commit()
