"""Adiciona checkpoint para retomada da importação Oracle.

Revision ID: 148ce2f4ddd8
Revises: 97693d0e62e4
"""

from alembic import op
import sqlalchemy as sa


# Identificação da migration
revision = "148ce2f4ddd8"
down_revision = "97693d0e62e4"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "inventario_importacoes",
        sa.Column(
            "ultimo_item_oracle",
            sa.BigInteger(),
            nullable=True
        ),
        schema="inventario"
    )


def downgrade():
    op.drop_column(
        "inventario_importacoes",
        "ultimo_item_oracle",
        schema="inventario"
    )
