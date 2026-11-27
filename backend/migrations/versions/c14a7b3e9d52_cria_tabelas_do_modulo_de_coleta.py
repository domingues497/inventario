"""cria tabelas do modulo de coleta avulsa

Revision ID: c14a7b3e9d52
Revises: a7543e8b5f8f
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "c14a7b3e9d52"
down_revision = "a7543e8b5f8f"
branch_labels = None
depends_on = None


def _semear_acesso():
    """
    Garante o módulo COLETA, as permissões e os vínculos de perfil
    em bancos já existentes, de forma idempotente.

    - ADMINISTRADOR e GESTOR recebem as permissões de coleta.
    - OPERADOR passa a ter acesso exclusivo ao módulo de coleta.
    """

    conexao = op.get_bind()

    conexao.execute(sa.text("""
        INSERT INTO inventario.modulos (codigo, nome, descricao)
        SELECT 'COLETA', 'Coleta',
               'Coleta avulsa de códigos, independente de inventário.'
        WHERE NOT EXISTS (
            SELECT 1 FROM inventario.modulos WHERE codigo = 'COLETA'
        )
    """))

    conexao.execute(sa.text("""
        INSERT INTO inventario.permissoes
            (modulo_id, codigo, nome, descricao)
        SELECT m.id, v.codigo, v.nome, v.descricao
        FROM (
            VALUES
            ('coleta.executar', 'Executar coleta',
             'Registrar e cancelar itens na coleta avulsa.'),
            ('coleta.finalizar', 'Finalizar coleta',
             'Finalizar a coleta avulsa.')
        ) AS v(codigo, nome, descricao)
        JOIN inventario.modulos m ON m.codigo = 'COLETA'
        WHERE NOT EXISTS (
            SELECT 1 FROM inventario.permissoes pe
            WHERE pe.codigo = v.codigo
        )
    """))

    conexao.execute(sa.text("""
        INSERT INTO inventario.perfil_permissoes
            (perfil_id, permissao_id)
        SELECT pf.id, pe.id
        FROM inventario.perfis pf
        JOIN inventario.permissoes pe
            ON pe.codigo IN ('coleta.executar', 'coleta.finalizar')
        WHERE pf.codigo IN ('ADMINISTRADOR', 'GESTOR')
          AND NOT EXISTS (
              SELECT 1 FROM inventario.perfil_permissoes x
              WHERE x.perfil_id = pf.id
                AND x.permissao_id = pe.id
          )
    """))

    conexao.execute(sa.text("""
        DELETE FROM inventario.perfil_permissoes pp
        USING inventario.perfis pf
        WHERE pp.perfil_id = pf.id
          AND pf.codigo = 'OPERADOR'
    """))

    conexao.execute(sa.text("""
        INSERT INTO inventario.perfil_permissoes
            (perfil_id, permissao_id)
        SELECT pf.id, pe.id
        FROM inventario.perfis pf
        JOIN inventario.permissoes pe
            ON pe.codigo IN ('coleta.executar', 'coleta.finalizar')
        WHERE pf.codigo = 'OPERADOR'
    """))


def upgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    tabelas = inspector.get_table_names(schema="inventario")

    if "inventario_coletas" not in tabelas:
        op.create_table(
            "inventario_coletas",

            sa.Column(
                "id",
                sa.BigInteger(),
                sa.Identity(always=True),
                primary_key=True,
                nullable=False
            ),

            sa.Column(
                "operador_id",
                sa.BigInteger(),
                nullable=False
            ),

            sa.Column(
                "status",
                sa.String(length=20),
                server_default="ABERTA",
                nullable=False
            ),

            sa.Column(
                "aberta_em",
                sa.DateTime(timezone=True),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False
            ),

            sa.Column(
                "finalizada_em",
                sa.DateTime(timezone=True),
                nullable=True
            ),

            sa.ForeignKeyConstraint(
                ["operador_id"],
                ["inventario.usuarios.id"],
                name="fk_coleta_operador"
            ),

            sa.CheckConstraint(
                "status IN ('ABERTA', 'FINALIZADA')",
                name="ck_coleta_status"
            ),

            schema="inventario"
        )

    indices_coletas = [
        indice["name"]
        for indice in inspector.get_indexes(
            "inventario_coletas",
            schema="inventario"
        )
    ] if "inventario_coletas" in inspector.get_table_names(
        schema="inventario"
    ) else []

    if "ix_coletas_operador_status" not in indices_coletas:
        op.create_index(
            "ix_coletas_operador_status",
            "inventario_coletas",
            ["operador_id", "status"],
            unique=False,
            schema="inventario"
        )

    tabelas = inspector.get_table_names(schema="inventario")

    if "inventario_coleta_itens" not in tabelas:
        op.create_table(
            "inventario_coleta_itens",

            sa.Column(
                "id",
                sa.BigInteger(),
                sa.Identity(always=True),
                primary_key=True,
                nullable=False
            ),

            sa.Column(
                "coleta_id",
                sa.BigInteger(),
                nullable=False
            ),

            sa.Column(
                "operador_id",
                sa.BigInteger(),
                nullable=False
            ),

            sa.Column(
                "codigo_lido",
                sa.String(length=50),
                nullable=False
            ),

            sa.Column(
                "quantidade",
                sa.Numeric(precision=18, scale=4),
                server_default="1",
                nullable=False
            ),

            sa.Column(
                "tipo_leitura",
                sa.String(length=20),
                server_default="UNITARIA",
                nullable=False
            ),

            sa.Column(
                "status",
                sa.String(length=20),
                server_default="ATIVA",
                nullable=False
            ),

            sa.Column(
                "lida_em",
                sa.DateTime(timezone=True),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False
            ),

            sa.Column(
                "alterada_por",
                sa.BigInteger(),
                nullable=True
            ),

            sa.Column(
                "alterada_em",
                sa.DateTime(timezone=True),
                nullable=True
            ),

            sa.Column(
                "motivo",
                sa.Text(),
                nullable=True
            ),

            sa.ForeignKeyConstraint(
                ["coleta_id"],
                ["inventario.inventario_coletas.id"],
                name="fk_coleta_item_coleta"
            ),

            sa.ForeignKeyConstraint(
                ["operador_id"],
                ["inventario.usuarios.id"],
                name="fk_coleta_item_operador"
            ),

            sa.ForeignKeyConstraint(
                ["alterada_por"],
                ["inventario.usuarios.id"],
                name="fk_coleta_item_alterada_por"
            ),

            sa.CheckConstraint(
                "status IN ('ATIVA', 'DESFEITA')",
                name="ck_coleta_item_status"
            ),

            sa.CheckConstraint(
                "tipo_leitura IN ('UNITARIA', 'BALANCA')",
                name="ck_coleta_item_tipo"
            ),

            sa.CheckConstraint(
                "quantidade > 0",
                name="ck_coleta_item_quantidade_positiva"
            ),

            schema="inventario"
        )

    indices_itens = [
        indice["name"]
        for indice in inspector.get_indexes(
            "inventario_coleta_itens",
            schema="inventario"
        )
    ] if "inventario_coleta_itens" in inspector.get_table_names(
        schema="inventario"
    ) else []

    if "ix_coleta_itens_coleta_status" not in indices_itens:
        op.create_index(
            "ix_coleta_itens_coleta_status",
            "inventario_coleta_itens",
            ["coleta_id", "status"],
            unique=False,
            schema="inventario"
        )

    _semear_acesso()


def downgrade():
    conexao = op.get_bind()
    inspector = inspect(conexao)

    tabelas = inspector.get_table_names(schema="inventario")

    if "inventario_coleta_itens" in tabelas:
        op.drop_table(
            "inventario_coleta_itens",
            schema="inventario"
        )

    if "inventario_coletas" in tabelas:
        op.drop_table(
            "inventario_coletas",
            schema="inventario"
        )
