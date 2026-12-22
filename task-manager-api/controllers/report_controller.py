from collections import Counter
from datetime import timedelta

from config.constants import (
    HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, STATUS_DONE, VALID_STATUSES,
)
from controllers.metrics import completion_rate
from database import utcnow
from errors import NotFoundError
from models.category import Category
from models.task import Task
from models.user import User


def _user_productivity(users):
    totals = Task.count_by_user()
    completed = Task.count_done_by_user()
    return [
        {
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': totals.get(user.id, 0),
            'completed_tasks': completed.get(user.id, 0),
            'completion_rate': completion_rate(completed.get(user.id, 0), totals.get(user.id, 0)),
        }
        for user in users
    ]


def get_summary():
    now = utcnow()
    recent_since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    by_status = Task.count_by_status()
    by_priority = Task.count_by_priority()
    overdue_tasks = Task.list_overdue()
    users = User.list_all()

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': sum(by_status.values()),
            'total_users': len(users),
            'total_categories': Category.count(),
        },
        'tasks_by_status': {status: by_status.get(status, 0) for status in VALID_STATUSES},
        'tasks_by_priority': {
            label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()
        },
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [
                {
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (now - task.due_date).days,
                }
                for task in overdue_tasks
            ],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count_created_since(recent_since),
            'tasks_completed_last_7_days': Task.count_done_since(recent_since),
        },
        'user_productivity': _user_productivity(users),
    }


def get_user_report(user_id):
    user = User.find(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')

    tasks = Task.list_by_user(user_id)
    by_status = Counter(task.status for task in tasks)
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': len(tasks),
            **{status: by_status[status] for status in VALID_STATUSES},
            'overdue': sum(task.is_overdue() for task in tasks),
            'high_priority': sum(task.priority <= HIGH_PRIORITY_MAX for task in tasks),
            'completion_rate': completion_rate(by_status[STATUS_DONE], len(tasks)),
        },
    }
