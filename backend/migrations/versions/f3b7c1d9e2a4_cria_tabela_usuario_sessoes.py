"""cria tabela de sessões de usuário (login único)

Revision ID: f3b7c1d9e2a4
Revises: e5f1a2b7c9d3
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "f3b7c1d9e2a4"
down_revision = "e5f1a2b7c9d3"
branch_labels = None
depends_on = None


def upgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    tabelas = inspector.get_table_names(schema="inventario")

    if "usuario_sessoes" in tabelas:
        return

    op.create_table(
        "usuario_sessoes",
        sa.Column(
            "id",
            sa.BigInteger,
            sa.Identity(always=True),
            primary_key=True
        ),
        sa.Column(
            "usuario_id",
            sa.BigInteger,
            sa.ForeignKey("inventario.usuarios.id"),
            nullable=False
        ),
        sa.Column("token", sa.String(64), nullable=False),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.current_timestamp()
        ),
        sa.Column(
            "ultimo_acesso_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.current_timestamp()
        ),
        sa.Column("ip", sa.String(64), nullable=True),
        sa.Column("user_agent", sa.String(255), nullable=True),
        sa.UniqueConstraint("token", name="uq_usuario_sessoes_token"),
        schema="inventario"
    )

    op.create_index(
        "uq_usuario_sessoes_usuario",
        "usuario_sessoes",
        ["usuario_id"],
        unique=True,
        schema="inventario"
    )


def downgrade():
    op.drop_index(
        "uq_usuario_sessoes_usuario",
        table_name="usuario_sessoes",
        schema="inventario"
    )

    op.drop_table("usuario_sessoes", schema="inventario")
