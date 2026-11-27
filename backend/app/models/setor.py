
from sqlalchemy import BigInteger, Boolean, DateTime, Identity
from sqlalchemy import String, func

from app.extensions import db


class Setor(db.Model):
    __tablename__ = "setores"
    __table_args__ = {"schema": "inventario"}

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    codigo = db.Column(
        db.String(30),
        nullable=False,
        unique=True
    )

    nome = db.Column(
        db.String(100),
        nullable=False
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

    def to_dict(self):
        return {
            "id": self.id,
            "codigo": self.codigo,
            "nome": self.nome,
            "ativo": self.ativo,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None
        }

    def __repr__(self):
        return f"<Setor {self.codigo}>"
