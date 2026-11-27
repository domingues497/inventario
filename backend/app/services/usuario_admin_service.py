import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db


logger = logging.getLogger(__name__)


def listar_usuarios():
    """
    Lista os usuários com os perfis atribuídos a cada um.
    """

    sql = text("""
        SELECT u.id,
               u.login_ad,
               u.nome,
               u.email,
               u.ativo,
               pf.id     AS perfil_id,
               pf.codigo AS perfil_codigo,
               pf.nome   AS perfil_nome
        FROM inventario.usuarios u
        LEFT JOIN inventario.usuario_perfis up
            ON up.usuario_id = u.id
        LEFT JOIN inventario.perfis pf
            ON pf.id = up.perfil_id
        ORDER BY u.nome, u.login_ad, pf.nome
    """)

    linhas = db.session.execute(sql).all()

    usuarios = {}

    for linha in linhas:
        registro = usuarios.get(linha.id)

        if registro is None:
            registro = {
                "id": linha.id,
                "login": linha.login_ad,
                "nome": linha.nome,
                "email": linha.email,
                "ativo": linha.ativo,
                "perfis": []
            }

            usuarios[linha.id] = registro

        if linha.perfil_id is not None:
            registro["perfis"].append({
                "id": linha.perfil_id,
                "codigo": linha.perfil_codigo,
                "nome": linha.perfil_nome
            })

    return list(usuarios.values())


def listar_perfis():
    """
    Lista os perfis disponíveis para atribuição.
    """

    sql = text("""
        SELECT id, codigo, nome, descricao, ativo
        FROM inventario.perfis
        ORDER BY nome
    """)

    return [
        {
            "id": linha.id,
            "codigo": linha.codigo,
            "nome": linha.nome,
            "descricao": linha.descricao,
            "ativo": linha.ativo
        }
        for linha in db.session.execute(sql).all()
    ]


def _usuario_existe(usuario_id):
    return db.session.execute(
        text(
            "SELECT 1 FROM inventario.usuarios WHERE id = :usuario_id"
        ),
        {"usuario_id": usuario_id}
    ).scalar() is not None


def _perfil_existe(perfil_id):
    return db.session.execute(
        text(
            "SELECT 1 FROM inventario.perfis WHERE id = :perfil_id"
        ),
        {"perfil_id": perfil_id}
    ).scalar() is not None


def atribuir_perfil(usuario_id, perfil_id, atribuido_por=None):
    """
    Atribui um perfil a um usuário.

    A operação é idempotente: se o vínculo já existir, nada muda.
    """

    try:
        if not _usuario_existe(usuario_id):
            raise ValueError("Usuário não encontrado.")

        if not _perfil_existe(perfil_id):
            raise ValueError("Perfil não encontrado.")

        db.session.execute(
            text("""
                INSERT INTO inventario.usuario_perfis
                    (usuario_id, perfil_id, atribuido_por)
                VALUES (:usuario_id, :perfil_id, :atribuido_por)
                ON CONFLICT (usuario_id, perfil_id) DO NOTHING
            """),
            {
                "usuario_id": usuario_id,
                "perfil_id": perfil_id,
                "atribuido_por": atribuido_por
            }
        )

        db.session.commit()

        return {
            "success": True,
            "message": "Perfil atribuído com sucesso."
        }

    except ValueError:
        db.session.rollback()
        raise

    except SQLAlchemyError:
        db.session.rollback()
        logger.exception("Erro ao atribuir perfil ao usuário.")
        raise


def remover_perfil(usuario_id, perfil_id):
    """
    Remove o vínculo de um perfil com um usuário.
    """

    try:
        if not _usuario_existe(usuario_id):
            raise ValueError("Usuário não encontrado.")

        resultado = db.session.execute(
            text("""
                DELETE FROM inventario.usuario_perfis
                WHERE usuario_id = :usuario_id
                  AND perfil_id = :perfil_id
            """),
            {
                "usuario_id": usuario_id,
                "perfil_id": perfil_id
            }
        )

        removidos = resultado.rowcount

        if removidos == 0:
            db.session.rollback()
            raise ValueError("O usuário não possui este perfil.")

        db.session.commit()

        return {
            "success": True,
            "message": "Perfil removido com sucesso."
        }

    except ValueError:
        db.session.rollback()
        raise

    except SQLAlchemyError:
        db.session.rollback()
        logger.exception("Erro ao remover perfil do usuário.")
        raise
