import hashlib
import hmac
import re

from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from config.constants import DEFAULT_ROLE
from database import PersistenceMixin, commit, db, utcnow
from errors import ConflictError

# Formato gravado por versões anteriores: MD5 em hexadecimal, sem salt.
LEGACY_MD5_HASH = re.compile(r'[0-9a-f]{32}')


class User(PersistenceMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        """Dados públicos do usuário. O hash da senha nunca sai daqui."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def save(self):
        """Grava; a violação da unicidade do e-mail vira 409.

        A consulta prévia do controller resolve o caso comum, mas duas requisições
        simultâneas podem passar por ela e parar na restrição UNIQUE do banco.
        """
        try:
            super().save()
        except IntegrityError as error:
            if 'users.email' in str(error.orig):
                raise ConflictError('Email já cadastrado') from None
            raise

    def set_password(self, plain_password):
        self.password = generate_password_hash(plain_password)

    def has_legacy_password(self):
        return bool(LEGACY_MD5_HASH.fullmatch(self.password))

    def check_password(self, plain_password):
        if self.has_legacy_password():
            # Só para verificar contas antigas; o login regrava com hash forte.
            legacy_hash = hashlib.md5(plain_password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy_hash)
        return check_password_hash(self.password, plain_password)

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalar(db.select(cls).filter_by(email=email))

    def delete_with_tasks(self):
        """Exclui o usuário e as tasks dele na mesma transação."""
        for task in self.tasks:
            db.session.delete(task)
        db.session.delete(self)
        commit()
