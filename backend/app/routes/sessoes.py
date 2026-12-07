import logging

from flask import Blueprint, jsonify

from app.extensions import db
from app.services.autorizacao_service import requer_permissao
from app.services.sessao_service import encerrar_sessao, listar_sessoes


logger = logging.getLogger(__name__)

sessoes_bp = Blueprint("sessoes", __name__)


@sessoes_bp.get("/")
@requer_permissao("usuarios.gerenciar")
def listar_sessoes_rota():
    """
    Lista as sessões ativas dos usuários (administradores).
    """

    try:
        return jsonify({
            "success": True,
            "sessoes": listar_sessoes()
        }), 200

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao listar as sessões ativas.")

        return jsonify({
            "success": False,
            "message": "Não foi possível carregar as sessões."
        }), 500


@sessoes_bp.delete("/<int:usuario_id>")
@requer_permissao("usuarios.gerenciar")
def encerrar_sessao_rota(usuario_id):
    """
    Encerra a sessão ativa de um usuário.
    """

    try:
        encerrada = encerrar_sessao(usuario_id)

        if not encerrada:
            return jsonify({
                "success": False,
                "message": "Este usuário não possui sessão ativa."
            }), 404

        return jsonify({
            "success": True,
            "message": "Sessão encerrada com sucesso."
        }), 200

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao encerrar a sessão do usuário.")

        return jsonify({
            "success": False,
            "message": "Não foi possível encerrar a sessão."
        }), 500
