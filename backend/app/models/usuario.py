from flask_login import UserMixin
from sqlalchemy import BigInteger, Boolean, DateTime, Identity
from sqlalchemy import String, func

from app.extensions import db


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"
    __table_args__ = {"schema": "inventario"}

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    login_ad = db.Column(
        String(150),
        nullable=False,
        unique=True
    )

    nome = db.Column(
        String(200),
        nullable=False
    )

    email = db.Column(
        String(200),
        nullable=True
    )

    ativo = db.Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true"
    )

    criado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    @property
    def is_active(self):
        return bool(self.ativo)

    def get_id(self):
        return str(self.id)

    def __repr__(self):
        return f"<Usuario {self.login_ad}>"
