import logging

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from app.extensions import db
from app.services.cofre_service import (
    atualizar_senha,
    criar_senha,
    listar_senhas,
    obter_senha,
    remover_senha
)


logger = logging.getLogger(__name__)

cofre_bp = Blueprint("cofre", __name__)


@cofre_bp.get("/")
@login_required
def listar_senhas_rota():
    """
    Lista as credenciais do usuário autenticado (sem as senhas).
    """

    try:
        return jsonify({
            "success": True,
            "credenciais": listar_senhas(current_user.id)
        }), 200

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao listar as credenciais do cofre.")

        return jsonify({
            "success": False,
            "message": "Não foi possível carregar as credenciais."
        }), 500


@cofre_bp.get("/<int:senha_id>")
@login_required
def obter_senha_rota(senha_id):
    """
    Retorna a credencial com a senha decifrada.
    """

    try:
        return jsonify({
            "success": True,
            "credencial": obter_senha(current_user.id, senha_id)
        }), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 404

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao abrir a credencial do cofre.")

        return jsonify({
            "success": False,
            "message": "Não foi possível abrir a credencial."
        }), 500


@cofre_bp.post("/")
@login_required
def criar_senha_rota():
    """
    Cria uma credencial para o usuário autenticado.
    """

    dados = request.get_json(silent=True) or {}

    try:
        return jsonify({
            "success": True,
            "message": "Credencial cadastrada com sucesso.",
            "credencial": criar_senha(current_user.id, dados)
        }), 201

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao cadastrar a credencial do cofre.")

        return jsonify({
            "success": False,
            "message": "Não foi possível cadastrar a credencial."
        }), 500


@cofre_bp.put("/<int:senha_id>")
@login_required
def atualizar_senha_rota(senha_id):
    """
    Atualiza uma credencial do usuário autenticado.
    """

    dados = request.get_json(silent=True) or {}

    try:
        return jsonify({
            "success": True,
            "message": "Credencial atualizada com sucesso.",
            "credencial": atualizar_senha(
                current_user.id,
                senha_id,
                dados
            )
        }), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao atualizar a credencial do cofre.")

        return jsonify({
            "success": False,
            "message": "Não foi possível atualizar a credencial."
        }), 500


@cofre_bp.delete("/<int:senha_id>")
@login_required
def remover_senha_rota(senha_id):
    """
    Remove uma credencial do usuário autenticado.
    """

    try:
        remover_senha(current_user.id, senha_id)

        return jsonify({
            "success": True,
            "message": "Credencial removida com sucesso."
        }), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 404

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao remover a credencial do cofre.")

        return jsonify({
            "success": False,
            "message": "Não foi possível remover a credencial."
        }), 500
