
"""adiciona quantidade e tipo de leitura

Revision ID: a7543e8b5f8f
Revises: 6f08fbfcd891
"""

from alembic import op
import sqlalchemy as sa


revision = 'a7543e8b5f8f'
down_revision = '6f08fbfcd891'
branch_labels = None
depends_on = None


def upgrade():

    with op.batch_alter_table(
        'inventario_leituras',
        schema='inventario'
    ) as batch_op:

        batch_op.add_column(
            sa.Column(
                'quantidade',
                sa.Numeric(18, 4),
                nullable=False,
                server_default='1'
            )
        )

        batch_op.add_column(
            sa.Column(
                'tipo_leitura',
                sa.String(20),
                nullable=False,
                server_default='UNITARIA'
            )
        )

        batch_op.create_check_constraint(
            'ck_leitura_tipo',
            "tipo_leitura IN ('UNITARIA', 'BALANCA')"
        )

        batch_op.create_check_constraint(
            'ck_leitura_quantidade_positiva',
            'quantidade > 0'
        )


def downgrade():

    with op.batch_alter_table(
        'inventario_leituras',
        schema='inventario'
    ) as batch_op:

        batch_op.drop_constraint(
            'ck_leitura_quantidade_positiva',
            type_='check'
        )

        batch_op.drop_constraint(
            'ck_leitura_tipo',
            type_='check'
        )

        batch_op.drop_column('tipo_leitura')
        batch_op.drop_column('quantidade')
