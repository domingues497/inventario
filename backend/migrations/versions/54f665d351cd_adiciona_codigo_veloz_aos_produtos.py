"""adiciona codigo veloz aos produtos

Revision ID: 54f665d351cd
Revises: 148ce2f4ddd8
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "54f665d351cd"
down_revision = "148ce2f4ddd8"
branch_labels = None
depends_on = None


def upgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    colunas = [
        coluna["name"]
        for coluna in inspector.get_columns(
            "inventario_produtos",
            schema="inventario"
        )
    ]

    if "codigo_veloz" not in colunas:
        op.add_column(
            "inventario_produtos",
            sa.Column(
                "codigo_veloz",
                sa.String(length=50),
                nullable=True
            ),
            schema="inventario"
        )


def downgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    colunas = [
        coluna["name"]
        for coluna in inspector.get_columns(
            "inventario_produtos",
            schema="inventario"
        )
    ]

    if "codigo_veloz" in colunas:
        op.drop_column(
            "inventario_produtos",
            "codigo_veloz",
            schema="inventario"
        )
