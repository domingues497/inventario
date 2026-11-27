
import logging
from functools import wraps

from flask import jsonify, request
from flask_login import current_user
from sqlalchemy import text

from app.extensions import db


logger = logging.getLogger(__name__)


def verificar_permissao(usuario_id, codigo_permissao):
    """
    Verifica se o usuário possui determinada permissão.

    A permissão é concedida quando:
    - O usuário está ativo.
    - Existe pelo menos um perfil ativo atribuído.
    - O perfil possui a permissão solicitada.
    - A permissão está ativa.
    - O módulo correspondente está ativo.

    As permissões de múltiplos perfis são somadas.
    """

    if not usuario_id or not codigo_permissao:
        return False

    sql = text("""
        SELECT EXISTS (
            SELECT 1
            FROM inventario.usuarios u

            JOIN inventario.usuario_perfis up
                ON up.usuario_id = u.id

            JOIN inventario.perfis pf
                ON pf.id = up.perfil_id

            JOIN inventario.perfil_permissoes pp
                ON pp.perfil_id = pf.id

            JOIN inventario.permissoes pe
                ON pe.id = pp.permissao_id

            JOIN inventario.modulos m
                ON m.id = pe.modulo_id

            WHERE u.id = :usuario_id
              AND u.ativo = TRUE
              AND pf.ativo = TRUE
              AND pe.ativo = TRUE
              AND m.ativo = TRUE
              AND pe.codigo = :codigo_permissao
        )
    """)

    resultado = db.session.execute(
        sql,
        {
            "usuario_id": usuario_id,
            "codigo_permissao": codigo_permissao
        }
    ).scalar()

    return bool(resultado)


def listar_permissoes_usuario(usuario_id):
    """
    Retorna a lista de códigos de permissões ativas do usuário.

    Aplica os mesmos critérios de verificar_permissao: usuário,
    perfis, permissões e módulos precisam estar ativos.
    """

    if not usuario_id:
        return []

    sql = text("""
        SELECT DISTINCT pe.codigo
        FROM inventario.usuarios u

        JOIN inventario.usuario_perfis up
            ON up.usuario_id = u.id

        JOIN inventario.perfis pf
            ON pf.id = up.perfil_id

        JOIN inventario.perfil_permissoes pp
            ON pp.perfil_id = pf.id

        JOIN inventario.permissoes pe
            ON pe.id = pp.permissao_id

        JOIN inventario.modulos m
            ON m.id = pe.modulo_id

        WHERE u.id = :usuario_id
          AND u.ativo = TRUE
          AND pf.ativo = TRUE
          AND pe.ativo = TRUE
          AND m.ativo = TRUE

        ORDER BY pe.codigo
    """)

    return list(
        db.session.execute(
            sql,
            {"usuario_id": usuario_id}
        ).scalars().all()
    )


def verificar_escopo(usuario_id, inventario_id=None, setor_id=None):
    """
    Verifica o escopo operacional do usuário.

    GLOBAL:
        Acesso a todos os inventários e setores.

    INVENTARIO:
        Acesso a todo o inventário informado.

    SETOR:
        Acesso somente ao setor informado dentro do inventário.

    Sem escopo:
        Acesso negado.

    Um escopo SETOR não autoriza operações que exigem
    acesso ao inventário inteiro.
    """

    if not usuario_id or not inventario_id:
        return False

    try:
        inventario_id = int(inventario_id)

        if setor_id is not None:
            setor_id = int(setor_id)

    except (TypeError, ValueError):
        return False

    if inventario_id <= 0:
        return False

    if setor_id is not None and setor_id <= 0:
        return False

    sql = text("""
        SELECT EXISTS (
            SELECT 1
            FROM inventario.usuarios u

            JOIN inventario.usuario_escopos ue
                ON ue.usuario_id = u.id

            WHERE u.id = :usuario_id
              AND u.ativo = TRUE

              AND (
                    ue.tipo_escopo = 'GLOBAL'

                    OR

                    (
                        ue.tipo_escopo = 'INVENTARIO'
                        AND ue.inventario_id = :inventario_id
                    )

                    OR

                    (
                        CAST(:setor_id AS BIGINT) IS NOT NULL
                        AND ue.tipo_escopo = 'SETOR'
                        AND ue.inventario_id = :inventario_id
                        AND ue.setor_id = CAST(:setor_id AS BIGINT)
                    )
              )

              AND EXISTS (
                    SELECT 1
                    FROM inventario.inventarios i
                    WHERE i.id = :inventario_id
              )

              AND (
                    CAST(:setor_id AS BIGINT) IS NULL

                    OR EXISTS (
                        SELECT 1
                        FROM inventario.inventario_setores ins
                        WHERE ins.inventario_id = :inventario_id
                          AND ins.setor_id = CAST(:setor_id AS BIGINT)
                          AND ins.ativo = TRUE
                    )
              )
        )
    """)


    resultado = db.session.execute(
        sql,
        {
            "usuario_id": usuario_id,
            "inventario_id": inventario_id,
            "setor_id": setor_id
        }
    ).scalar()

    return bool(resultado)


def requer_permissao(codigo_permissao):
    """
    Decorator para proteger uma rota por permissão funcional.

    Exemplo:

        @requer_permissao("inventario.visualizar")
        def listar_inventarios():
            ...
    """

    def decorator(funcao):

        @wraps(funcao)
        def wrapper(*args, **kwargs):

            if not current_user.is_authenticated:
                return jsonify({
                    "success": False,
                    "message": "Autenticação necessária."
                }), 401

            if not current_user.is_active:
                return jsonify({
                    "success": False,
                    "message": "Usuário inativo."
                }), 403

            try:
                autorizado = verificar_permissao(
                    usuario_id=current_user.id,
                    codigo_permissao=codigo_permissao
                )

            except Exception:
                db.session.rollback()
                logger.exception(
                    "Erro ao verificar permissão: %s",
                    codigo_permissao
                )

                return jsonify({
                    "success": False,
                    "message": "Não foi possível validar as permissões."
                }), 500

            if not autorizado:
                return jsonify({
                    "success": False,
                    "message": "Você não possui permissão para esta operação."
                }), 403

            return funcao(*args, **kwargs)

        return wrapper

    return decorator


def requer_escopo(
    inventario_param="inventario_id",
    setor_param=None
):
    """
    Decorator para proteger uma rota por escopo.

    Os parâmetros devem existir na URL da rota.

    Exemplo para inventário:

        @requer_escopo()
        def consultar_inventario(inventario_id):
            ...

    Exemplo para setor:

        @requer_escopo(setor_param="setor_id")
        def consultar_setor(inventario_id, setor_id):
            ...
    """

    def decorator(funcao):

        @wraps(funcao)
        def wrapper(*args, **kwargs):

            if not current_user.is_authenticated:
                return jsonify({
                    "success": False,
                    "message": "Autenticação necessária."
                }), 401

            if not current_user.is_active:
                return jsonify({
                    "success": False,
                    "message": "Usuário inativo."
                }), 403

            parametros = request.view_args or {}

            inventario_id = kwargs.get(
                inventario_param,
                parametros.get(inventario_param)
            )

            setor_id = None

            if setor_param:
                setor_id = kwargs.get(
                    setor_param,
                    parametros.get(setor_param)
                )

            try:
                autorizado = verificar_escopo(
                    usuario_id=current_user.id,
                    inventario_id=inventario_id,
                    setor_id=setor_id
                )

            except Exception:
                db.session.rollback()
                logger.exception(
                    "Erro ao verificar escopo do usuário."
                )

                return jsonify({
                    "success": False,
                    "message": "Não foi possível validar o escopo de acesso."
                }), 500

            if not autorizado:
                return jsonify({
                    "success": False,
                    "message": "Você não possui acesso a este inventário ou setor."
                }), 403

            return funcao(*args, **kwargs)

        return wrapper

    return decorator

def requer_acesso(
    permissao,
    exige_inventario=True,
    exige_setor=False,
    inventario_param="inventario_id",
    setor_param="setor_id"
):
    """
    Decorator combinado de autorização.

    Exige:
    - Usuário autenticado e ativo.
    - Permissão funcional ativa.
    - Escopo compatível com o inventário.
    - Escopo compatível com o setor, quando exigido.

    Os identificadores devem vir dos parâmetros da URL.
    """

    if exige_setor and not exige_inventario:
        raise ValueError(
            "A exigência de setor também exige inventário."
        )

    def decorator(funcao):

        @wraps(funcao)
        def wrapper(*args, **kwargs):

            # 1. Autenticação
            if not current_user.is_authenticated:
                return jsonify({
                    "success": False,
                    "message": "Autenticação necessária."
                }), 401

            if not current_user.is_active:
                return jsonify({
                    "success": False,
                    "message": "Usuário inativo."
                }), 403

            try:
                # 2. Permissão funcional
                autorizado = verificar_permissao(
                    usuario_id=current_user.id,
                    codigo_permissao=permissao
                )

                if not autorizado:
                    return jsonify({
                        "success": False,
                        "message": "Você não possui permissão para esta operação."
                    }), 403

                # 3. Escopo operacional
                if exige_inventario:

                    parametros = request.view_args or {}

                    inventario_id = kwargs.get(
                        inventario_param,
                        parametros.get(inventario_param)
                    )

                    setor_id = None

                    if exige_setor:
                        setor_id = kwargs.get(
                            setor_param,
                            parametros.get(setor_param)
                        )

                    if inventario_id is None:
                        return jsonify({
                            "success": False,
                            "message": "Identificador do inventário não informado na rota."
                        }), 400

                    if exige_setor and setor_id is None:
                        return jsonify({
                            "success": False,
                            "message": "Identificador do setor não informado na rota."
                        }), 400

                    autorizado = verificar_escopo(
                        usuario_id=current_user.id,
                        inventario_id=inventario_id,
                        setor_id=setor_id
                    )

                    if not autorizado:
                        return jsonify({
                            "success": False,
                            "message": "Você não possui acesso a este inventário ou setor."
                        }), 403

            except Exception:
                db.session.rollback()

                logger.exception(
                    "Erro durante a autorização da rota. "
                    "Permissão solicitada: %s",
                    permissao
                )

                return jsonify({
                    "success": False,
                    "message": "Não foi possível validar sua autorização."
                }), 500

            return funcao(*args, **kwargs)

        return wrapper

    return decorator
