"""cria tabela do cofre de senhas

Revision ID: e5f1a2b7c9d3
Revises: d2b5c8f1a3e7
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "e5f1a2b7c9d3"
down_revision = "d2b5c8f1a3e7"
branch_labels = None
depends_on = None


def upgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    tabelas = inspector.get_table_names(schema="inventario")

    if "cofre_senhas" in tabelas:
        return

    op.create_table(
        "cofre_senhas",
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
        sa.Column("titulo", sa.String(150), nullable=False),
        sa.Column("ip", sa.String(120), nullable=True),
        sa.Column("usuario_acesso", sa.String(150), nullable=True),
        sa.Column("senha_cifrada", sa.Text, nullable=False),
        sa.Column("observacao", sa.Text, nullable=True),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.current_timestamp()
        ),
        sa.Column(
            "atualizado_em",
            sa.DateTime(timezone=True),
            nullable=True
        ),
        schema="inventario"
    )

    op.create_index(
        "ix_cofre_senhas_usuario",
        "cofre_senhas",
        ["usuario_id"],
        schema="inventario"
    )


def downgrade():
    op.drop_index(
        "ix_cofre_senhas_usuario",
        table_name="cofre_senhas",
        schema="inventario"
    )

    op.drop_table("cofre_senhas", schema="inventario")
