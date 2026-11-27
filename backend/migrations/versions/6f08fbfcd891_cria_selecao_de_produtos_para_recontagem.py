"""cria selecao de produtos para recontagem

Revision ID: 6f08fbfcd891
Revises: 54f665d351cd
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "6f08fbfcd891"
down_revision = "54f665d351cd"
branch_labels = None
depends_on = None


def upgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    tabelas = inspector.get_table_names(schema="inventario")

    if "inventario_recontagem_produtos" not in tabelas:
        op.create_table(
            "inventario_recontagem_produtos",

            sa.Column(
                "id",
                sa.BigInteger(),
                sa.Identity(always=True),
                primary_key=True,
                nullable=False
            ),

            sa.Column(
                "contagem_id",
                sa.BigInteger(),
                nullable=False
            ),

            sa.Column(
                "inventario_id",
                sa.BigInteger(),
                nullable=False
            ),

            sa.Column(
                "setor_id",
                sa.BigInteger(),
                nullable=False
            ),

            sa.Column(
                "produto_id",
                sa.BigInteger(),
                nullable=False
            ),

            sa.Column(
                "solicitado_por",
                sa.BigInteger(),
                nullable=False
            ),

            sa.Column(
                "solicitado_em",
                sa.DateTime(timezone=True),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False
            ),

            sa.Column(
                "observacao",
                sa.Text(),
                nullable=True
            ),

            sa.ForeignKeyConstraint(
                ["contagem_id", "inventario_id", "setor_id"],
                [
                    "inventario.inventario_contagens.id",
                    "inventario.inventario_contagens.inventario_id",
                    "inventario.inventario_contagens.setor_id"
                ],
                name="fk_recontagem_produto_contagem"
            ),

            sa.ForeignKeyConstraint(
                ["produto_id", "inventario_id"],
                [
                    "inventario.inventario_produtos.id",
                    "inventario.inventario_produtos.inventario_id"
                ],
                name="fk_recontagem_produto_produto"
            ),

            sa.ForeignKeyConstraint(
                ["solicitado_por"],
                ["inventario.usuarios.id"]
            ),

            sa.UniqueConstraint(
                "contagem_id",
                "produto_id",
                name="uq_recontagem_produto"
            ),

            schema="inventario"
        )

    indices = [
        indice["name"]
        for indice in inspector.get_indexes(
            "inventario_recontagem_produtos",
            schema="inventario"
        )
    ] if "inventario_recontagem_produtos" in tabelas else []

    if "ix_recontagem_produtos_contagem" not in indices:
        op.create_index(
            "ix_recontagem_produtos_contagem",
            "inventario_recontagem_produtos",
            ["contagem_id"],
            unique=False,
            schema="inventario"
        )


def downgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    tabelas = inspector.get_table_names(schema="inventario")

    if "inventario_recontagem_produtos" in tabelas:
        op.drop_table(
            "inventario_recontagem_produtos",
            schema="inventario"
        )
