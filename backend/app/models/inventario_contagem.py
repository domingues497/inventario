from sqlalchemy import (
    BigInteger,
    DateTime,
    Identity,
    String,
    SmallInteger,
    Text,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
    CheckConstraint,
    Index,
    text,
    func
)

from app.extensions import db


class InventarioContagem(db.Model):
    __tablename__ = "inventario_contagens"

    __table_args__ = (
        UniqueConstraint(
            "id",
            "inventario_id",
            "setor_id",
            name="uq_contagem_referencia"
        ),

        ForeignKeyConstraint(
            ["contagem_origem_id", "inventario_id", "setor_id"],
            [
                "inventario.inventario_contagens.id",
                "inventario.inventario_contagens.inventario_id",
                "inventario.inventario_contagens.setor_id"
            ],
            name="fk_contagem_origem"
        ),

        CheckConstraint(
            "status IN ('ABERTA', 'FINALIZADA', 'CANCELADA')",
            name="ck_contagem_status"
        ),

        CheckConstraint(
            """
            (
                tipo = 'PRIMEIRA'
                AND numero_etapa = 1
                AND contagem_origem_id IS NULL
            )
            OR
            (
                tipo = 'RECONTAGEM'
                AND numero_etapa > 1
                AND contagem_origem_id IS NOT NULL
            )
            """,
            name="ck_contagem_tipo_etapa"
        ),

        Index(
            "ix_contagens_inventario_setor",
            "inventario_id",
            "setor_id"
        ),

        Index(
            "ix_contagens_origem",
            "contagem_origem_id"
        ),

        Index(
            "uq_contagem_primeira_por_setor",
            "inventario_id",
            "setor_id",
            unique=True,
            postgresql_where=text("tipo = 'PRIMEIRA'")
        ),

        Index(
            "uq_contagem_recontagem_etapa",
            "contagem_origem_id",
            "numero_etapa",
            unique=True,
            postgresql_where=text("tipo = 'RECONTAGEM'")
        ),

        {"schema": "inventario"}
    )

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

    contagem_origem_id = db.Column(
        BigInteger,
        nullable=True
    )

    tipo = db.Column(
        String(20),
        nullable=False
    )

    numero_etapa = db.Column(
        SmallInteger,
        nullable=False
    )

    status = db.Column(
        String(20),
        nullable=False,
        default="ABERTA",
        server_default="ABERTA"
    )

    operador_id = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=False
    )

    iniciada_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    finalizada_em = db.Column(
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
            "inventario_id": self.inventario_id,
            "setor_id": self.setor_id,
            "contagem_origem_id": self.contagem_origem_id,
            "tipo": self.tipo,
            "numero_etapa": self.numero_etapa,
            "status": self.status,
            "operador_id": self.operador_id,
            "iniciada_em": (
                self.iniciada_em.isoformat()
                if self.iniciada_em else None
            ),
            "finalizada_em": (
                self.finalizada_em.isoformat()
                if self.finalizada_em else None
            ),
            "observacao": self.observacao
        }

    def __repr__(self):
        return (
            f"<InventarioContagem {self.id} "
            f"- {self.tipo} - {self.status}>"
        )
