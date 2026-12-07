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
from app.services.sessao_service import (
    SessaoAtivaError,
    SessaoNaoRegistradaError,
    atualizar_ultimo_acesso,
    encerrar_sessao,
    estado_sessao,
    registrar_sessao
)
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

    ip = (request.headers.get("X-Forwarded-For") or
          request.remote_addr or "")
    ip = ip.split(",")[0].strip()[:64]
    agente = (request.headers.get("User-Agent") or "")[:255]

    try:
        token = registrar_sessao(usuario.id, ip=ip, user_agent=agente)

    except SessaoAtivaError as erro:
        logger.warning(
            "Login bloqueado (sessão ativa em outro dispositivo): %s",
            usuario.login_ad
        )

        return jsonify({
            "success": False,
            "code": "sessao_ativa",
            "message": str(erro)
        }), 409

    except SessaoNaoRegistradaError as erro:
        logger.error(
            "Sessão não registrada no banco para %s.",
            usuario.login_ad
        )

        return jsonify({
            "success": False,
            "code": "sessao_nao_gravada",
            "message": str(erro)
        }), 503

    if not login_user(usuario, remember=False, fresh=True):
        encerrar_sessao(usuario.id, token)

        return jsonify({
            "success": False,
            "message": "Acesso não autorizado."
        }), 403

    session["sid"] = token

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
    Retorna os dados do usuário da sessão atual e o tempo restante
    até a sessão expirar por inatividade.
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
        },
        "sessao": estado_sessao(current_user.id, session.get("sid"))
    })


@auth_bp.post("/heartbeat")
@login_required
def heartbeat():
    """
    Renova o heartbeat da sessão, mantendo-a ativa enquanto o
    navegador estiver aberto, e informa o tempo restante até a
    expiração por inatividade.
    """

    estado = atualizar_ultimo_acesso(current_user.id, session.get("sid"))

    if estado is None:
        return jsonify({
            "success": False,
            "code": "sessao_invalida",
            "message": "Sessão encerrada."
        }), 401

    return jsonify({
        "success": True,
        "sessao": estado
    })


@auth_bp.post("/logout")
@login_required
def logout():
    """
    Encerra a sessão atual.
    """

    encerrar_sessao(current_user.id)
    logout_user()

    return jsonify({
        "success": True,
        "message": "Sessão encerrada."
    })
