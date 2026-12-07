"""adiciona ultima_atividade_em na tabela usuario_sessoes

Revision ID: b6d9f2a4c7e1
Revises: f3b7c1d9e2a4
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "b6d9f2a4c7e1"
down_revision = "f3b7c1d9e2a4"
branch_labels = None
depends_on = None


def upgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    colunas = [
        coluna["name"]
        for coluna in inspector.get_columns(
            "usuario_sessoes",
            schema="inventario"
        )
    ]

    if "ultima_atividade_em" in colunas:
        return

    op.add_column(
        "usuario_sessoes",
        sa.Column(
            "ultima_atividade_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.current_timestamp()
        ),
        schema="inventario"
    )


def downgrade():
    op.drop_column(
        "usuario_sessoes",
        "ultima_atividade_em",
        schema="inventario"
    )
