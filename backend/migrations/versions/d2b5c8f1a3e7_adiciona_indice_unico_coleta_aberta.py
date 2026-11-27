"""adiciona indice unico de coleta aberta por operador

Revision ID: d2b5c8f1a3e7
Revises: c14a7b3e9d52
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "d2b5c8f1a3e7"
down_revision = "c14a7b3e9d52"
branch_labels = None
depends_on = None


NOME_INDICE = "uq_coleta_aberta_por_operador"


def _finalizar_coletas_duplicadas():
    """
    Garante que cada operador tenha no máximo uma coleta
    ABERTA antes de criar o índice único parcial.

    Mantém a coleta aberta de maior id e finaliza as demais.
    """

    conexao = op.get_bind()

    conexao.execute(sa.text("""
        UPDATE inventario.inventario_coletas c
        SET status = 'FINALIZADA',
            finalizada_em = CURRENT_TIMESTAMP
        WHERE c.status = 'ABERTA'
          AND EXISTS (
              SELECT 1
              FROM inventario.inventario_coletas c2
              WHERE c2.operador_id = c.operador_id
                AND c2.status = 'ABERTA'
                AND c2.id > c.id
          )
    """))


def upgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    indices = [
        indice["name"]
        for indice in inspector.get_indexes(
            "inventario_coletas",
            schema="inventario"
        )
    ]

    if NOME_INDICE in indices:
        return

    _finalizar_coletas_duplicadas()

    op.create_index(
        NOME_INDICE,
        "inventario_coletas",
        ["operador_id"],
        unique=True,
        schema="inventario",
        postgresql_where=sa.text("status = 'ABERTA'")
    )


def downgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    indices = [
        indice["name"]
        for indice in inspector.get_indexes(
            "inventario_coletas",
            schema="inventario"
        )
    ]

    if NOME_INDICE in indices:
        op.drop_index(
            NOME_INDICE,
            table_name="inventario_coletas",
            schema="inventario"
        )
