
from sqlalchemy import (
    BigInteger,
    DateTime,
    Identity,
    String,
    Text,
    ForeignKey,
    CheckConstraint,
    Index,
    Numeric,
    func,
    text
)

from app.extensions import db


class InventarioColeta(db.Model):
    """
    Coleta avulsa: cada sessão de trabalho do operador.

    Não depende de inventário nem de setor. Cada abertura do
    módulo reaproveita a coleta aberta do operador; quando não
    existe, uma nova é criada (numerada por id incremental).
    """

    __tablename__ = "inventario_coletas"

    __table_args__ = (
        CheckConstraint(
            "status IN ('ABERTA', 'FINALIZADA')",
            name="ck_coleta_status"
        ),

        Index(
            "ix_coletas_operador_status",
            "operador_id",
            "status"
        ),

        # Garante no banco apenas UMA coleta ABERTA por operador,
        # evitando duplicidade quando duas requisições concorrentes
        # tentam abrir a coleta ao mesmo tempo.
        Index(
            "uq_coleta_aberta_por_operador",
            "operador_id",
            unique=True,
            postgresql_where=text("status = 'ABERTA'")
        ),

        {"schema": "inventario"}
    )

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    operador_id = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=False
    )

    status = db.Column(
        String(20),
        nullable=False,
        default="ABERTA",
        server_default="ABERTA"
    )

    aberta_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    finalizada_em = db.Column(
        DateTime(timezone=True),
        nullable=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "operador_id": self.operador_id,
            "status": self.status,
            "aberta_em": (
                self.aberta_em.isoformat()
                if self.aberta_em else None
            ),
            "finalizada_em": (
                self.finalizada_em.isoformat()
                if self.finalizada_em else None
            )
        }

    def __repr__(self):
        return (
            f"<InventarioColeta {self.id} "
            f"- operador {self.operador_id} - {self.status}>"
        )


class InventarioColetaItem(db.Model):
    """
    Item registrado em uma coleta avulsa.

    Não referencia produto nem inventário: guarda apenas o
    código lido e a quantidade. Cada leitura UNITARIA representa
    uma unidade; leitura BALANCA registra o peso (kg).
    """

    __tablename__ = "inventario_coleta_itens"

    __table_args__ = (
        CheckConstraint(
            "status IN ('ATIVA', 'DESFEITA')",
            name="ck_coleta_item_status"
        ),

        CheckConstraint(
            "tipo_leitura IN ('UNITARIA', 'BALANCA')",
            name="ck_coleta_item_tipo"
        ),

        CheckConstraint(
            "quantidade > 0",
            name="ck_coleta_item_quantidade_positiva"
        ),

        Index(
            "ix_coleta_itens_coleta_status",
            "coleta_id",
            "status"
        ),

        {"schema": "inventario"}
    )

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    coleta_id = db.Column(
        BigInteger,
        ForeignKey("inventario.inventario_coletas.id"),
        nullable=False
    )

    operador_id = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=False
    )

    codigo_lido = db.Column(
        String(50),
        nullable=False
    )

    quantidade = db.Column(
        Numeric(18, 4),
        nullable=False,
        default=1,
        server_default="1"
    )

    tipo_leitura = db.Column(
        String(20),
        nullable=False,
        default="UNITARIA",
        server_default="UNITARIA"
    )

    status = db.Column(
        String(20),
        nullable=False,
        default="ATIVA",
        server_default="ATIVA"
    )

    lida_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    alterada_por = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=True
    )

    alterada_em = db.Column(
        DateTime(timezone=True),
        nullable=True
    )

    motivo = db.Column(
        Text,
        nullable=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "coleta_id": self.coleta_id,
            "operador_id": self.operador_id,
            "codigo_lido": self.codigo_lido,
            "quantidade": str(self.quantidade),
            "tipo_leitura": self.tipo_leitura,
            "status": self.status,
            "lida_em": (
                self.lida_em.isoformat()
                if self.lida_em else None
            ),
            "alterada_por": self.alterada_por,
            "alterada_em": (
                self.alterada_em.isoformat()
                if self.alterada_em else None
            ),
            "motivo": self.motivo
        }

    def __repr__(self):
        return (
            f"<InventarioColetaItem {self.id} "
            f"- {self.codigo_lido} - {self.quantidade} "
            f"- {self.tipo_leitura} - {self.status}>"
        )
