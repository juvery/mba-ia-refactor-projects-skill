import logging

from config.constants import DEFAULT_COLOR
from controllers import validation
from errors import NotFoundError
from models.category import Category
from models.task import Task

logger = logging.getLogger(__name__)

FIELD_VALIDATORS = {
    'name': validation.validate_name,
    'description': validation.validate_description,
    'color': validation.validate_color,
}


def _get_or_404(category_id):
    category = Category.find(category_id)
    if not category:
        raise NotFoundError('Categoria não encontrada')
    return category


def _save(category, data):
    fields = {
        field: validate(data[field])
        for field, validate in FIELD_VALIDATORS.items() if field in data
    }
    for field, value in fields.items():
        setattr(category, field, value)
    category.save()
    return category.to_dict()


def list_categories():
    task_counts = Task.count_by_category()
    return [
        {**category.to_dict(), 'task_count': task_counts.get(category.id, 0)}
        for category in Category.list_all()
    ]


def create_category(data):
    validation.require_body(data)
    defaults = {'name': None, 'description': '', 'color': DEFAULT_COLOR}
    result = _save(Category(), {**defaults, **data})
    logger.info('Categoria criada: id=%s', result['id'])
    return result


def update_category(category_id, data):
    category = _get_or_404(category_id)
    result = _save(category, validation.require_body(data, allow_empty=True))
    logger.info('Categoria atualizada: id=%s', category_id)
    return result


def delete_category(category_id):
    _get_or_404(category_id).delete()
    logger.info('Categoria deletada: id=%s', category_id)
