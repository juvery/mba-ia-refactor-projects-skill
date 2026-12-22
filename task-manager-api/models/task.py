from sqlalchemy.orm import joinedload

from config.constants import DEFAULT_PRIORITY, FINAL_STATUSES, STATUS_DONE, STATUS_PENDING
from database import PersistenceMixin, db, utcnow


class Task(PersistenceMixin, db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=STATUS_PENDING)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }

    def touch(self):
        """Marca a alteração mesmo quando nenhum valor mudou."""
        self.updated_at = utcnow()

    # Regra de atraso: is_overdue() para uma task carregada e
    # _overdue_conditions() para consultas. As duas devem mudar juntas.
    def is_overdue(self):
        return bool(
            self.due_date
            and self.due_date < utcnow()
            and self.status not in FINAL_STATUSES
        )

    @classmethod
    def _overdue_conditions(cls):
        return cls.due_date < utcnow(), cls.status.not_in(FINAL_STATUSES)

    @classmethod
    def list_overdue(cls):
        query = db.select(cls).where(*cls._overdue_conditions()).order_by(cls.id)
        return db.session.scalars(query).all()

    @classmethod
    def count_overdue(cls):
        return cls.count(*cls._overdue_conditions())

    @classmethod
    def list_with_relations(cls):
        query = (
            db.select(cls)
            .options(joinedload(cls.user), joinedload(cls.category))
            .order_by(cls.id)
        )
        return db.session.scalars(query).all()

    @classmethod
    def list_by_user(cls, user_id):
        query = db.select(cls).filter_by(user_id=user_id).order_by(cls.id)
        return db.session.scalars(query).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        query = db.select(cls).order_by(cls.id)
        if text:
            pattern = f'%{text}%'
            query = query.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return db.session.scalars(query).all()

    @classmethod
    def _count_by(cls, column):
        query = db.select(column, db.func.count()).group_by(column)
        return {value: total for value, total in db.session.execute(query)}

    @classmethod
    def count_by_status(cls):
        return cls._count_by(cls.status)

    @classmethod
    def count_by_priority(cls):
        return cls._count_by(cls.priority)

    @classmethod
    def count_by_user(cls):
        return cls._count_by(cls.user_id)

    @classmethod
    def count_by_category(cls):
        return cls._count_by(cls.category_id)

    @classmethod
    def count_done_by_user(cls):
        query = (
            db.select(cls.user_id, db.func.count())
            .where(cls.status == STATUS_DONE)
            .group_by(cls.user_id)
        )
        return {user_id: total for user_id, total in db.session.execute(query)}

    @classmethod
    def count_created_since(cls, moment):
        return cls.count(cls.created_at >= moment)

    @classmethod
    def count_done_since(cls, moment):
        return cls.count(cls.status == STATUS_DONE, cls.updated_at >= moment)
