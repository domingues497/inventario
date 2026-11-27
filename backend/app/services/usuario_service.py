import logging

from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Usuario


logger = logging.getLogger(__name__)

PERFIL_PADRAO = "OPERADOR"


def _atribuir_perfil_padrao(usuario_id):
    """
    Atribui o perfil padrão (OPERADOR) a um usuário recém-criado.

    Caso o perfil não exista, a atribuição é ignorada para não
    impedir a autenticação.
    """

    perfil_id = db.session.execute(
        text(
            "SELECT id FROM inventario.perfis WHERE codigo = :codigo"
        ),
        {"codigo": PERFIL_PADRAO}
    ).scalar()

    if perfil_id is None:
        logger.warning(
            "Perfil padrão %s não encontrado. "
            "Nenhum perfil atribuído ao usuário %s.",
            PERFIL_PADRAO,
            usuario_id
        )
        return

    db.session.execute(
        text("""
            INSERT INTO inventario.usuario_perfis
                (usuario_id, perfil_id)
            VALUES (:usuario_id, :perfil_id)
            ON CONFLICT (usuario_id, perfil_id) DO NOTHING
        """),
        {
            "usuario_id": usuario_id,
            "perfil_id": perfil_id
        }
    )

    logger.info(
        "Perfil %s atribuído ao usuário %s.",
        PERFIL_PADRAO,
        usuario_id
    )


def sincronizar_usuario(dados_ad):
    """
    Cria ou atualiza o cadastro local de um usuário autenticado no AD.

    Regras:
    - Login AD é a chave de identificação.
    - Usuário inexistente é cadastrado como ativo e recebe o
      perfil padrão (OPERADOR).
    - Usuário existente tem nome e e-mail atualizados.
    - O campo ativo nunca é alterado automaticamente.
    - Nenhuma senha é armazenada.
    """

    login = (dados_ad.get("login") or "").strip().lower()
    nome = (dados_ad.get("nome") or "").strip()
    email = (dados_ad.get("email") or "").strip() or None

    if not login:
        raise ValueError("Login AD não informado.")

    if not nome:
        raise ValueError("Nome do usuário não informado pelo AD.")

    if len(login) > 150:
        raise ValueError("Login excede 150 caracteres.")

    if len(nome) > 200:
        raise ValueError("Nome excede 200 caracteres.")

    if email and len(email) > 200:
        raise ValueError("E-mail excede 200 caracteres.")

    try:
        usuario = db.session.execute(
            select(Usuario)
            .where(Usuario.login_ad == login)
            .with_for_update()
        ).scalar_one_or_none()

        if usuario is None:
            usuario = Usuario(
                login_ad=login,
                nome=nome,
                email=email,
                ativo=True
            )

            db.session.add(usuario)
            db.session.flush()

            _atribuir_perfil_padrao(usuario.id)

            logger.info(
                "Usuário local criado a partir do AD: %s",
                login
            )

        else:
            usuario.nome = nome
            usuario.email = email

            logger.info(
                "Cadastro local sincronizado com AD: %s",
                login
            )

        db.session.commit()

        return usuario

    except SQLAlchemyError:
        db.session.rollback()

        logger.exception(
            "Erro ao sincronizar usuário com PostgreSQL."
        )

        raise

    except Exception:
        db.session.rollback()
        raise
