import logging

from config.constants import DEFAULT_PRIORITY, STATUS_DONE, STATUS_PENDING, VALID_STATUSES
from controllers import validation
from controllers.metrics import completion_rate
from errors import NotFoundError, ValidationError
from models.category import Category
from models.task import Task
from models.user import User

logger = logging.getLogger(__name__)


def _get_or_404(task_id):
    task = Task.find(task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    return task


def _resolve_reference(model, value, invalid_message, missing_message):
    """Devolve o id de um registro existente, ou None quando não há vínculo.

    Só null desfaz o vínculo. Id que não é inteiro positivo (inclusive texto
    vazio) responde 400; inteiro válido inexistente, 404.
    """
    if value is None:
        return None
    record = model.find(validation.parse_id(value, invalid_message))
    if not record:
        raise NotFoundError(missing_message)
    return record.id


def _resolve_user(value):
    return _resolve_reference(User, value, 'Usuário inválido', 'Usuário não encontrado')


def _resolve_category(value):
    return _resolve_reference(Category, value, 'Categoria inválida', 'Categoria não encontrada')


FIELD_PARSERS = {
    'title': validation.validate_title,
    'description': validation.validate_description,
    'status': validation.validate_status,
    'priority': validation.validate_priority,
    'user_id': _resolve_user,
    'category_id': _resolve_category,
    'due_date': validation.parse_due_date,
    'tags': validation.parse_tags,
}


def _parse_fields(data):
    """Valida os campos presentes, na mesma ordem para criação e alteração."""
    return {field: parse(data[field]) for field, parse in FIELD_PARSERS.items() if field in data}


def _apply(task, fields):
    for field, value in fields.items():
        setattr(task, field, value)


def list_tasks():
    return [
        {
            **task.to_dict(),
            'overdue': task.is_overdue(),
            'user_name': task.user.name if task.user else None,
            'category_name': task.category.name if task.category else None,
        }
        for task in Task.list_with_relations()
    ]


def get_task(task_id):
    task = _get_or_404(task_id)
    return {**task.to_dict(), 'overdue': task.is_overdue()}


def create_task(data):
    validation.require_body(data)
    if not data.get('title'):
        raise ValidationError('Título é obrigatório')
    defaults = {'description': '', 'status': STATUS_PENDING, 'priority': DEFAULT_PRIORITY}
    task = Task()
    _apply(task, _parse_fields({**defaults, **data}))
    task.save()
    logger.info('Task criada: id=%s', task.id)
    return task.to_dict()


def update_task(task_id, data):
    task = _get_or_404(task_id)
    validation.require_body(data)
    _apply(task, _parse_fields(data))
    task.touch()
    task.save()
    logger.info('Task atualizada: id=%s', task.id)
    return task.to_dict()


def delete_task(task_id):
    _get_or_404(task_id).delete()
    logger.info('Task deletada: id=%s', task_id)


def search_tasks(text, status, priority, user_id):
    tasks = Task.search(
        text=text,
        status=status,
        priority=validation.parse_int_filter(priority, 'Prioridade inválida'),
        user_id=validation.parse_int_filter(user_id, 'Usuário inválido'),
    )
    return [task.to_dict() for task in tasks]


def get_stats():
    by_status = Task.count_by_status()
    total = sum(by_status.values())
    return {
        'total': total,
        **{status: by_status.get(status, 0) for status in VALID_STATUSES},
        'overdue': Task.count_overdue(),
        'completion_rate': completion_rate(by_status.get(STATUS_DONE, 0), total),
    }
