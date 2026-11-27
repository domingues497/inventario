
from sqlalchemy import BigInteger, Boolean, DateTime, Identity
from sqlalchemy import ForeignKey, func

from app.extensions import db


class InventarioSetor(db.Model):
    __tablename__ = "inventario_setores"
    __table_args__ = {"schema": "inventario"}

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    inventario_id = db.Column(
        BigInteger,
        ForeignKey("inventario.inventarios.id"),
        nullable=False
    )

    setor_id = db.Column(
        BigInteger,
        ForeignKey("inventario.setores.id"),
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
            "inventario_id": self.inventario_id,
            "setor_id": self.setor_id,
            "ativo": self.ativo,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None
        }

    def __repr__(self):
        return f"<InventarioSetor inventario={self.inventario_id} setor={self.setor_id}>"
