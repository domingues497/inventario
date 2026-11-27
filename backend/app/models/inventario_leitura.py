
from sqlalchemy import (
    BigInteger,
    DateTime,
    Identity,
    String,
    Text,
    ForeignKey,
    CheckConstraint,
    Index,
    Numeric,
    func
)

from app.extensions import db


class InventarioLeitura(db.Model):
    __tablename__ = "inventario_leituras"

    __table_args__ = (
        CheckConstraint(
            "status IN ('ATIVA', 'DESFEITA', 'REMOVIDA')",
            name="ck_leitura_status"
        ),

        CheckConstraint(
            "tipo_leitura IN ('UNITARIA', 'BALANCA')",
            name="ck_leitura_tipo"
        ),

        CheckConstraint(
            "quantidade > 0",
            name="ck_leitura_quantidade_positiva"
        ),

        Index(
            "ix_leituras_data",
            "lida_em"
        ),

        Index(
            "ix_leituras_item_status",
            "contagem_item_id",
            "status"
        ),

        {"schema": "inventario"}
    )

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    contagem_item_id = db.Column(
        BigInteger,
        ForeignKey(
            "inventario.inventario_contagem_itens.id"
        ),
        nullable=False
    )

    operador_id = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=False
    )

    codigo_lido = db.Column(
        String(50),
        nullable=False
    )

    quantidade = db.Column(
        Numeric(18, 4),
        nullable=False,
        default=1,
        server_default="1"
    )

    tipo_leitura = db.Column(
        String(20),
        nullable=False,
        default="UNITARIA",
        server_default="UNITARIA"
    )

    status = db.Column(
        String(20),
        nullable=False,
        default="ATIVA",
        server_default="ATIVA"
    )

    lida_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    alterada_por = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=True
    )

    alterada_em = db.Column(
        DateTime(timezone=True),
        nullable=True
    )

    motivo = db.Column(
        Text,
        nullable=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "contagem_item_id": self.contagem_item_id,
            "operador_id": self.operador_id,
            "codigo_lido": self.codigo_lido,
            "quantidade": str(self.quantidade),
            "tipo_leitura": self.tipo_leitura,
            "status": self.status,
            "lida_em": (
                self.lida_em.isoformat()
                if self.lida_em else None
            ),
            "alterada_por": self.alterada_por,
            "alterada_em": (
                self.alterada_em.isoformat()
                if self.alterada_em else None
            ),
            "motivo": self.motivo
        }

    def __repr__(self):
        return (
            f"<InventarioLeitura {self.id} "
            f"- {self.codigo_lido} - {self.quantidade} "
            f"- {self.tipo_leitura} - {self.status}>"
        )
