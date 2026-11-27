
from sqlalchemy import BigInteger, DateTime, Identity, String, Text
from sqlalchemy import ForeignKey, func

from app.extensions import db


class Inventario(db.Model):
    __tablename__ = "inventarios"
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

    descricao = db.Column(
        db.String(200),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="RASCUNHO",
        server_default="RASCUNHO"
    )

    criado_por = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=False
    )

    criado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    aberto_em = db.Column(
        DateTime(timezone=True),
        nullable=True
    )

    finalizado_em = db.Column(
        DateTime(timezone=True),
        nullable=True
    )

    observacao = db.Column(
        Text,
        nullable=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "codigo": self.codigo,
            "descricao": self.descricao,
            "status": self.status,
            "criado_por": self.criado_por,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None,
            "aberto_em": self.aberto_em.isoformat() if self.aberto_em else None,
            "finalizado_em": self.finalizado_em.isoformat() if self.finalizado_em else None,
            "observacao": self.observacao
        }

    def __repr__(self):
        return f"<Inventario {self.codigo}>"
