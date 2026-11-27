from sqlalchemy import (
    BigInteger,
    Identity,
    DateTime,
    Text,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
    Index,
    func
)

from app.extensions import db


class InventarioRecontagemProduto(db.Model):
    __tablename__ = "inventario_recontagem_produtos"

    __table_args__ = (
        UniqueConstraint(
            "contagem_id",
            "produto_id",
            name="uq_recontagem_produto"
        ),

        ForeignKeyConstraint(
            ["contagem_id", "inventario_id", "setor_id"],
            [
                "inventario.inventario_contagens.id",
                "inventario.inventario_contagens.inventario_id",
                "inventario.inventario_contagens.setor_id"
            ],
            name="fk_recontagem_produto_contagem"
        ),

        ForeignKeyConstraint(
            ["produto_id", "inventario_id"],
            [
                "inventario.inventario_produtos.id",
                "inventario.inventario_produtos.inventario_id"
            ],
            name="fk_recontagem_produto_produto"
        ),

        Index(
            "ix_recontagem_produtos_contagem",
            "contagem_id"
        ),

        {"schema": "inventario"}
    )

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    contagem_id = db.Column(
        BigInteger,
        nullable=False
    )

    inventario_id = db.Column(
        BigInteger,
        nullable=False
    )

    setor_id = db.Column(
        BigInteger,
        nullable=False
    )

    produto_id = db.Column(
        BigInteger,
        nullable=False
    )

    solicitado_por = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=False
    )

    solicitado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    observacao = db.Column(
        Text,
        nullable=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "contagem_id": self.contagem_id,
            "inventario_id": self.inventario_id,
            "setor_id": self.setor_id,
            "produto_id": self.produto_id,
            "solicitado_por": self.solicitado_por,
            "solicitado_em": (
                self.solicitado_em.isoformat()
                if self.solicitado_em else None
            ),
            "observacao": self.observacao
        }
