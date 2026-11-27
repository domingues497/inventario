from sqlalchemy import BigInteger, DateTime, Identity, String, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db


class InventarioAuditoria(db.Model):
    __tablename__ = "inventario_auditoria"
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

    usuario_id = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=True
    )

    operacao = db.Column(
        String(50),
        nullable=False
    )

    entidade = db.Column(
        String(60),
        nullable=False
    )

    entidade_id = db.Column(
        BigInteger,
        nullable=True
    )

    detalhes = db.Column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}"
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
            "usuario_id": self.usuario_id,
            "operacao": self.operacao,
            "entidade": self.entidade,
            "entidade_id": self.entidade_id,
            "detalhes": self.detalhes,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None
        }

    def __repr__(self):
        return f"<InventarioAuditoria {self.id} - {self.operacao}>"
