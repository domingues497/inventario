from flask import Flask, jsonify, session
from flask_wtf.csrf import CSRFError

from app.config import Config
from app.extensions import db, migrate, login_manager, csrf
from app.models import Usuario
from app.routes import register_routes
from app.services.sessao_service import validar_sessao


@login_manager.user_loader
def load_user(user_id):
    """
    Recupera o usuário da sessão.

    Usuários inativos e sessões que não correspondem à sessão ativa
    registrada no banco (login único) não mantêm a sessão válida.
    """

    try:
        usuario = db.session.get(Usuario, int(user_id))

    except (TypeError, ValueError):
        return None

    if usuario is None or not usuario.ativo:
        return None

    if not validar_sessao(usuario.id, session.get("sid")):
        return None

    return usuario


@login_manager.unauthorized_handler
def unauthorized():
    return jsonify({
        "success": False,
        "message": "Autenticação necessária."
    }), 401


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    # Inicialização das extensões
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = None
    csrf.init_app(app)

    # Configuração do Flask-Login
    login_manager.session_protection = "basic"

    # Falha de CSRF responde em JSON para o frontend renovar o token
    # e repetir a requisição, em vez de devolver HTML.
    @app.errorhandler(CSRFError)
    def tratar_erro_csrf(erro):
        return jsonify({
            "success": False,
            "code": "csrf",
            "message": (
                "Sessão de segurança expirada. "
                "A requisição será repetida automaticamente."
            )
        }), 400

    # Registro das rotas
    register_routes(app)

    return app
