import logging

from flask import Blueprint, jsonify, request
from flask import session
from flask_login import (
    current_user,
    login_required,
    login_user,
    logout_user
)
from flask_wtf.csrf import generate_csrf

from app.services.autorizacao_service import listar_permissoes_usuario
from app.services.ldap_service import authenticate_ldap
from app.services.usuario_service import sincronizar_usuario


logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)


@auth_bp.get("/csrf")
def csrf_token():
    """
    Retorna o token CSRF para as próximas requisições POST.
    """

    return jsonify({
        "csrf_token": generate_csrf()
    })


@auth_bp.post("/login")
def login():
    """
    Autentica no Active Directory e cria a sessão local.
    """

    dados = request.get_json(silent=True) or {}

    username = (dados.get("username") or "").strip()
    password = dados.get("password") or ""

    if not username or not password:
        return jsonify({
            "success": False,
            "message": "Informe login e senha."
        }), 400

    dados_ad = authenticate_ldap(username, password)

    if not dados_ad:
        return jsonify({
            "success": False,
            "message": "Usuário ou senha inválidos."
        }), 401

    try:
        usuario = sincronizar_usuario(dados_ad)

    except Exception:
        logger.exception(
            "Erro ao sincronizar usuário autenticado no AD."
        )

        return jsonify({
            "success": False,
            "message": "Não foi possível concluir a autenticação."
        }), 500

    if not usuario.ativo:
        return jsonify({
            "success": False,
            "message": "Usuário inativo. Procure o administrador do sistema."
        }), 403

    if not login_user(usuario, remember=False, fresh=True):
        return jsonify({
            "success": False,
            "message": "Acesso não autorizado."
        }), 403
    session.permanent = True 

    return jsonify({
        "success": True,
        "message": "Autenticação realizada com sucesso.",
        "usuario": {
            "id": usuario.id,
            "login": usuario.login_ad,
            "nome": usuario.nome,
            "email": usuario.email,
            "permissoes": listar_permissoes_usuario(usuario.id)
        }
    }), 200


@auth_bp.get("/me")
@login_required
def me():
    """
    Retorna os dados do usuário da sessão atual.
    """

    return jsonify({
        "success": True,
        "usuario": {
            "id": current_user.id,
            "login": current_user.login_ad,
            "nome": current_user.nome,
            "email": current_user.email,
            "ativo": current_user.ativo,
            "permissoes": listar_permissoes_usuario(current_user.id)
        }
    })


@auth_bp.post("/logout")
@login_required
def logout():
    """
    Encerra a sessão atual.
    """

    logout_user()

    return jsonify({
        "success": True,
        "message": "Sessão encerrada."
    })
