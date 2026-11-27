import logging

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.extensions import db
from app.services.autorizacao_service import requer_permissao
from app.services.usuario_admin_service import (
    atribuir_perfil,
    listar_perfis,
    listar_usuarios,
    remover_perfil
)


logger = logging.getLogger(__name__)

usuarios_bp = Blueprint("usuarios", __name__)


@usuarios_bp.get("/")
@requer_permissao("usuarios.visualizar")
def listar_usuarios_rota():
    """
    Lista os usuários e os perfis disponíveis para atribuição.
    """

    try:
        return jsonify({
            "success": True,
            "usuarios": listar_usuarios(),
            "perfis": listar_perfis()
        }), 200

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao listar usuários.")

        return jsonify({
            "success": False,
            "message": "Não foi possível carregar os usuários."
        }), 500


@usuarios_bp.post("/<int:usuario_id>/perfis")
@requer_permissao("usuarios.gerenciar")
def atribuir_perfil_rota(usuario_id):
    """
    Atribui um perfil a um usuário.
    """

    dados = request.get_json(silent=True) or {}
    perfil_id = dados.get("perfil_id")

    try:
        perfil_id = int(perfil_id)

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Informe um perfil válido."
        }), 400

    try:
        return jsonify(
            atribuir_perfil(usuario_id, perfil_id, current_user.id)
        ), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        logger.exception("Erro ao atribuir perfil ao usuário.")

        return jsonify({
            "success": False,
            "message": "Não foi possível atribuir o perfil."
        }), 500


@usuarios_bp.delete("/<int:usuario_id>/perfis/<int:perfil_id>")
@requer_permissao("usuarios.gerenciar")
def remover_perfil_rota(usuario_id, perfil_id):
    """
    Remove um perfil de um usuário.
    """

    try:
        return jsonify(
            remover_perfil(usuario_id, perfil_id)
        ), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        logger.exception("Erro ao remover perfil do usuário.")

        return jsonify({
            "success": False,
            "message": "Não foi possível remover o perfil."
        }), 500
