from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Identity,
    String,
    Text,
    UniqueConstraint,
    ForeignKeyConstraint,
    func
)
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db


class InventarioImportacao(db.Model):
    __tablename__ = "inventario_importacoes"
    __table_args__ = {"schema": "inventario"}

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    inventario_id = db.Column(
        BigInteger,
        ForeignKey("inventario.inventarios.id"),
        nullable=False,
        unique=True
    )

    status = db.Column(
        String(20),
        nullable=False,
        default="PENDENTE",
        server_default="PENDENTE"
    )

    usuario_id = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=False
    )

    inicio_em = db.Column(DateTime(timezone=True), nullable=True)
    finalizado_em = db.Column(DateTime(timezone=True), nullable=True)

    total_oracle = db.Column(
        BigInteger, nullable=False, server_default="0"
    )

    total_importado = db.Column(
        BigInteger, nullable=False, server_default="0"
    )

    total_erros = db.Column(
        BigInteger, nullable=False, server_default="0"
    )

    total_sem_codigo = db.Column(
        BigInteger, nullable=False, server_default="0"
    )

    lote_atual = db.Column(
        BigInteger, nullable=False, server_default="0"
    )

    ultimo_item_oracle = db.Column(
        BigInteger, nullable=True
    )

    mensagem_erro = db.Column(Text, nullable=True)

    criado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    atualizado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    def to_dict(self):
        return {
            "id": self.id,
            "inventario_id": self.inventario_id,
            "status": self.status,
            "usuario_id": self.usuario_id,
            "inicio_em": self.inicio_em.isoformat() if self.inicio_em else None,
            "finalizado_em": self.finalizado_em.isoformat() if self.finalizado_em else None,
            "total_oracle": self.total_oracle,
            "total_importado": self.total_importado,
            "total_erros": self.total_erros,
            "total_sem_codigo": self.total_sem_codigo,
            "lote_atual": self.lote_atual,
            "ultimo_item_oracle": self.ultimo_item_oracle,
            "mensagem_erro": self.mensagem_erro,
            "criado_em": self.criado_em.isoformat() if self.criado_em else None,
            "atualizado_em": self.atualizado_em.isoformat() if self.atualizado_em else None
        }


class InventarioImportacaoErro(db.Model):
    __tablename__ = "inventario_importacao_erros"
    __table_args__ = {"schema": "inventario"}

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    importacao_id = db.Column(
        BigInteger,
        ForeignKey(
            "inventario.inventario_importacoes.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    tipo = db.Column(String(40), nullable=False)
    codigo_oracle = db.Column(String(50), nullable=True)
    codigo_barras = db.Column(String(50), nullable=True)
    mensagem = db.Column(Text, nullable=False)

    dados_origem = db.Column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}"
    )

    criado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )


class InventarioProduto(db.Model):
    __tablename__ = "inventario_produtos"

    __table_args__ = (
        UniqueConstraint(
            "id",
            "inventario_id",
            name="uq_produto_id_inventario"
        ),
        UniqueConstraint(
            "inventario_id",
            "codigo_oracle",
            name="uq_produto_oracle_inventario"
        ),
        {"schema": "inventario"}
    )

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    inventario_id = db.Column(
        BigInteger,
        ForeignKey("inventario.inventarios.id"),
        nullable=False
    )

    codigo_oracle = db.Column(String(50), nullable=True)
    descricao = db.Column(String(250), nullable=False)

    cadastrado_oracle = db.Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false"
    )

    criado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    importacao_id = db.Column(
        BigInteger,
        ForeignKey("inventario.inventario_importacoes.id"),
        nullable=True
    )

    origem_cadastro = db.Column(
        String(20),
        nullable=False,
        default="ORACLE",
        server_default="ORACLE"
    )

    codigo_coopera = db.Column(String(50), nullable=True)
    almoxarifado = db.Column(String(50), nullable=True)
    codigo_veloz = db.Column(String(50), nullable=True)
    ativo_oracle = db.Column(String(10), nullable=True)
    unidade = db.Column(String(30), nullable=True)
    grupo_oracle = db.Column(String(50), nullable=True)
    descricao_grupo = db.Column(String(200), nullable=True)


class InventarioCodigoBarras(db.Model):
    __tablename__ = "inventario_codigos_barras"

    __table_args__ = (
        ForeignKeyConstraint(
            ["produto_id", "inventario_id"],
            [
                "inventario.inventario_produtos.id",
                "inventario.inventario_produtos.inventario_id"
            ],
            name="fk_barcode_produto"
        ),
        {"schema": "inventario"}
    )

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    inventario_id = db.Column(
        BigInteger,
        ForeignKey("inventario.inventarios.id"),
        nullable=False
    )

    produto_id = db.Column(
        BigInteger,
        nullable=False
    )

    codigo_barras = db.Column(
        String(50),
        nullable=False
    )

    criado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    importacao_id = db.Column(
        BigInteger,
        ForeignKey("inventario.inventario_importacoes.id"),
        nullable=True
    )

    origem = db.Column(
        String(20),
        nullable=False,
        default="ORACLE",
        server_default="ORACLE"
    )
