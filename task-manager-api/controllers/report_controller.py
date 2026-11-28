from datetime import timedelta

from controllers.errors import ApiError
from models.constants import HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_DAYS
from utils.clock import utc_now


def _completion_rate(done, total):
    return round((done / total) * 100, 2) if total > 0 else 0


class ReportController:
    def __init__(self, tasks, users, categories):
        self._tasks = tasks
        self._users = users
        self._categories = categories

    def summary(self):
        now = utc_now()
        since = now - timedelta(days=RECENT_DAYS)
        by_status = self._tasks.count_by_status()
        by_priority = self._tasks.count_by_priority()
        totals_by_user = self._tasks.totals_by_user()

        user_stats = []
        for user in self._users.list_all():
            total, completed = totals_by_user.get(user.id, (0, 0))
            user_stats.append({
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': _completion_rate(completed, total),
            })

        overdue = self._tasks.list_overdue(now)
        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': self._tasks.count(),
                'total_users': self._users.count(),
                'total_categories': self._categories.count(),
            },
            'tasks_by_status': {
                status: by_status.get(status, 0)
                for status in ('pending', 'in_progress', 'done', 'cancelled')
            },
            'tasks_by_priority': {
                label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()
            },
            'overdue': {
                'count': len(overdue),
                'tasks': [
                    {
                        'id': task.id,
                        'title': task.title,
                        'due_date': str(task.due_date),
                        'days_overdue': (now - task.due_date).days,
                    }
                    for task in overdue
                ],
            },
            'recent_activity': {
                'tasks_created_last_7_days': self._tasks.count_created_since(since),
                'tasks_completed_last_7_days': self._tasks.count_done_updated_since(since),
            },
            'user_productivity': user_stats,
        }, 200

    def user_report(self, user_id):
        user = self._users.get(user_id)
        if not user:
            raise ApiError('Usuário não encontrado', 404)

        now = utc_now()
        tasks = self._tasks.list_by_user(user_id)
        counts = {'done': 0, 'pending': 0, 'in_progress': 0, 'cancelled': 0}
        for task in tasks:
            if task.status in counts:
                counts[task.status] += 1

        total = len(tasks)
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': total,
                'done': counts['done'],
                'pending': counts['pending'],
                'in_progress': counts['in_progress'],
                'cancelled': counts['cancelled'],
                'overdue': sum(1 for task in tasks if task.is_overdue(now)),
                'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
                'completion_rate': _completion_rate(counts['done'], total),
            },
        }, 200
