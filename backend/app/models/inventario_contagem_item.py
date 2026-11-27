from sqlalchemy import (
    BigInteger,
    DateTime,
    Identity,
    ForeignKeyConstraint,
    UniqueConstraint,
    Index,
    func
)

from app.extensions import db


class InventarioContagemItem(db.Model):
    __tablename__ = "inventario_contagem_itens"

    __table_args__ = (
        UniqueConstraint(
            "id",
            "contagem_id",
            name="uq_item_id_contagem"
        ),

        UniqueConstraint(
            "contagem_id",
            "produto_id",
            name="uq_item_produto_contagem"
        ),

        ForeignKeyConstraint(
            ["contagem_id", "inventario_id", "setor_id"],
            [
                "inventario.inventario_contagens.id",
                "inventario.inventario_contagens.inventario_id",
                "inventario.inventario_contagens.setor_id"
            ],
            name="fk_item_contagem"
        ),

        ForeignKeyConstraint(
            ["produto_id", "inventario_id"],
            [
                "inventario.inventario_produtos.id",
                "inventario.inventario_produtos.inventario_id"
            ],
            name="fk_item_produto"
        ),

        Index(
            "ix_itens_produto",
            "produto_id"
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

    criado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    def __repr__(self):
        return (
            f"<InventarioContagemItem {self.id} "
            f"- Produto {self.produto_id}>"
        )
