from flask import Flask, jsonify

from app.config import Config
from app.extensions import db, migrate, login_manager, csrf
from app.models import Usuario
from app.routes import register_routes


@login_manager.user_loader
def load_user(user_id):
    """
    Recupera o usuário da sessão.

    Usuários inativos não podem manter uma sessão válida.
    """

    try:
        usuario = db.session.get(Usuario, int(user_id))

        if usuario is None or not usuario.ativo:
            return None

        return usuario

    except (TypeError, ValueError):
        return None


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

    # Registro das rotas
    register_routes(app)

    return app
