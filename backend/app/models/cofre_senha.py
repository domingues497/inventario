from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    Text,
    func
)

from app.extensions import db


class CofreSenha(db.Model):
    """
    Credencial do cofre de senhas, sempre pertencente a um usuário.

    A senha é gravada cifrada (Fernet) em senha_cifrada e só é
    decifrada sob demanda. Cada usuário acessa apenas as suas.
    """

    __tablename__ = "cofre_senhas"
    __table_args__ = (
        Index(
            "ix_cofre_senhas_usuario",
            "usuario_id"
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

    titulo = db.Column(
        String(150),
        nullable=False
    )

    ip = db.Column(
        String(120),
        nullable=True
    )

    usuario_acesso = db.Column(
        String(150),
        nullable=True
    )

    senha_cifrada = db.Column(
        Text,
        nullable=False
    )

    observacao = db.Column(
        Text,
        nullable=True
    )

    criado_em = db.Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.current_timestamp()
    )

    atualizado_em = db.Column(
        DateTime(timezone=True),
        nullable=True,
        onupdate=func.current_timestamp()
    )

    def __repr__(self):
        return f"<CofreSenha {self.id} {self.titulo}>"
