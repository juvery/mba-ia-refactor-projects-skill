import logging

from config.constants import DEFAULT_ROLE
from controllers import validation
from errors import (
    ConflictError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError,
)
from models.task import Task
from models.user import User

logger = logging.getLogger(__name__)

USER_TASK_FIELDS = ('id', 'title', 'description', 'status', 'priority', 'created_at', 'due_date')

FIELD_VALIDATORS = {
    'name': validation.validate_name,
    'email': validation.validate_email,
    'password': validation.validate_password,
    'role': validation.validate_role,
    'active': validation.validate_active,
}


def _get_or_404(user_id):
    user = User.find(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    return user


def _parse_fields(data):
    return {
        field: validate(data[field])
        for field, validate in FIELD_VALIDATORS.items() if field in data
    }


def _ensure_email_available(email, user_id=None):
    existing = User.find_by_email(email)
    if existing and existing.id != user_id:
        raise ConflictError('Email já cadastrado')


def _apply(user, fields):
    fields = dict(fields)
    password = fields.pop('password', None)
    if password is not None:
        user.set_password(password)
    for field, value in fields.items():
        setattr(user, field, value)


def _changes_privileged_data(user, fields):
    return (
        'password' in fields
        or fields.get('role', user.role) != user.role
        or fields.get('active', user.active) != user.active
    )


def list_users():
    task_counts = Task.count_by_user()
    return [
        {**user.to_dict(), 'task_count': task_counts.get(user.id, 0)}
        for user in User.list_all()
    ]


def get_user(user_id):
    user = _get_or_404(user_id)
    return {**user.to_dict(), 'tasks': [task.to_dict() for task in Task.list_by_user(user_id)]}


def create_user(data, is_admin):
    validation.require_body(data)
    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    if not data.get('email'):
        raise ValidationError('Email é obrigatório')
    if not data.get('password'):
        raise ValidationError('Senha é obrigatória')

    # Uma conta nova nasce sempre ativa; active só pode ser alterado depois.
    requested = {field: value for field, value in data.items() if field != 'active'}
    fields = _parse_fields({'role': DEFAULT_ROLE, **requested})
    if fields['role'] != DEFAULT_ROLE and not is_admin:
        raise UnauthorizedError('Somente administradores podem atribuir esse papel')
    _ensure_email_available(fields['email'])

    user = User()
    _apply(user, fields)
    user.save()
    logger.info('Usuário criado: id=%s', user.id)
    return user.to_dict()


def update_user(user_id, data, is_admin):
    user = _get_or_404(user_id)
    fields = _parse_fields(validation.require_body(data))
    if _changes_privileged_data(user, fields) and not is_admin:
        raise UnauthorizedError('Somente administradores podem alterar senha, papel ou situação')
    if 'email' in fields:
        _ensure_email_available(fields['email'], user_id)
    _apply(user, fields)
    user.save()
    logger.info('Usuário atualizado: id=%s', user.id)
    return user.to_dict()


def delete_user(user_id):
    _get_or_404(user_id).delete_with_tasks()
    logger.info('Usuário deletado: id=%s', user_id)


def list_user_tasks(user_id):
    _get_or_404(user_id)
    result = []
    for task in Task.list_by_user(user_id):
        data = task.to_dict()
        result.append({
            **{field: data[field] for field in USER_TASK_FIELDS},
            'overdue': task.is_overdue(),
        })
    return result


def login(data):
    validation.require_body(data)
    email, password = data.get('email'), data.get('password')
    if not (email and password and isinstance(email, str) and isinstance(password, str)):
        raise ValidationError('Email e senha são obrigatórios')
    validation.require_utf8(email, 'Email inválido')
    validation.require_utf8(password, 'Senha inválida')

    user = User.find_by_email(email)
    if not user or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    if user.has_legacy_password():
        user.set_password(password)
        user.save()
        logger.info('Hash de senha legado atualizado: id=%s', user.id)

    # TODO: este token não é verificado por nenhuma rota. Trocar por um token
    # assinado depende da decisão de produto sobre autenticação.
    return {'user': user.to_dict(), 'token': f'fake-jwt-token-{user.id}'}
