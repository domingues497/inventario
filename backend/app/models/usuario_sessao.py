from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    func
)

from app.extensions import db


class UsuarioSessao(db.Model):
    """
    Sessão ativa de um usuário (login único).

    Existe no máximo UMA linha por usuário. A linha é criada no login
    e removida no logout. Quando o navegador é fechado sem logout, a
    linha fica obsoleta (sem heartbeat) e é substituída no próximo
    login após SESSION_STALE_SECONDS.
    """

    __tablename__ = "usuario_sessoes"

    __table_args__ = (
        Index(
            "uq_usuario_sessoes_usuario",
            "usuario_id",
            unique=True
        ),
        {"schema": "inventario"}
    )

    id = db.Column(
        BigInteger,
        Identity(always=True),
        primary_key=True
    )

    usuario_id = db.Column(
        BigInteger,
        ForeignKey("inventario.usuarios.id"),
        nullable=False
    )

    token = db.Column(
        String(64),
        nullable=False,
        unique=True
    )

    criado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    ultimo_acesso_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    # Última ação real do usuário (registrar item, salvar, navegar).
    # O heartbeat automático não a atualiza — serve para expirar a
    # sessão por inatividade.
    ultima_atividade_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    ip = db.Column(String(64), nullable=True)

    user_agent = db.Column(String(255), nullable=True)

    def __repr__(self):
        return (
            f"<UsuarioSessao usuario={self.usuario_id} "
            f"visto={self.ultimo_acesso_em}>"
        )
