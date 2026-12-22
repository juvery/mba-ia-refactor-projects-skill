from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utcnow():
    """Agora em UTC, sem fuso: é o formato em que as datas já estão gravadas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def commit():
    """Confirma a transação atual e a desfaz por inteiro se algo falhar."""
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


class PersistenceMixin:
    """Acesso a dados comum aos models."""

    @classmethod
    def find(cls, record_id):
        return db.session.get(cls, record_id)

    @classmethod
    def list_all(cls):
        return db.session.scalars(db.select(cls).order_by(cls.id)).all()

    @classmethod
    def count(cls, *conditions):
        query = db.select(db.func.count()).select_from(cls).where(*conditions)
        return db.session.scalar(query)

    def save(self):
        db.session.add(self)
        commit()

    def delete(self):
        db.session.delete(self)
        commit()
