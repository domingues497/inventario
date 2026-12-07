import logging
import os

from flask import Flask, jsonify, request, session
from flask_wtf.csrf import CSRFError

from app.config import Config
from app.extensions import db, migrate, login_manager, csrf
from app.models import Usuario
from app.routes import register_routes
from app.services.sessao_service import verificar_atividade


logger = logging.getLogger(__name__)


def _configurar_logging():
    """
    Garante que os logs da aplicação (inclusive de erro HTTP) apareçam
    na saída do serviço. O nível é controlado por LOG_LEVEL (padrão INFO).
    """

    nivel = getattr(
        logging,
        os.getenv("LOG_LEVEL", "INFO").upper(),
        logging.INFO
    )

    raiz = logging.getLogger()

    if not raiz.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(
            "%(asctime)s %(levelname)s [%(name)s] %(message)s"
        ))
        raiz.addHandler(handler)

    raiz.setLevel(nivel)


def _ip_requisicao():
    encaminhado = request.headers.get("X-Forwarded-For")

    if encaminhado:
        return encaminhado.split(",")[0].strip()

    return request.remote_addr or "-"


@login_manager.user_loader
def load_user(user_id):
    """
    Recupera o usuário da sessão.

    Usuários inativos, sessões que não correspondem à sessão ativa
    registrada no banco (login único) ou sessões expiradas por
    inatividade não mantêm a sessão válida.
    """

    try:
        usuario = db.session.get(Usuario, int(user_id))

    except (TypeError, ValueError):
        return None

    if usuario is None or not usuario.ativo:
        return None

    # Toda ação real renova o prazo de inatividade. O heartbeat
    # automático não conta — senão a sessão nunca expiraria.
    renovar = not request.path.endswith("/auth/heartbeat")

    if not verificar_atividade(
        usuario.id,
        session.get("sid"),
        renovar=renovar
    ):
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

    _configurar_logging()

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
        logger.warning(
            "CSRF inválido em %s %s | ip=%s | motivo=%s",
            request.method,
            request.path,
            _ip_requisicao(),
            getattr(erro, "description", "") or str(erro)
        )

        return jsonify({
            "success": False,
            "code": "csrf",
            "message": (
                "Sessão de segurança expirada. "
                "A requisição será repetida automaticamente."
            )
        }), 400

    # Registra qualquer resposta de erro (4xx/5xx) para diagnóstico.
    # Facilita identificar a origem de um 400 sem precisar reproduzir.
    @app.after_request
    def registrar_respostas_de_erro(resposta):
        if resposta.status_code < 400:
            return resposta

        corpo = resposta.get_json(silent=True)

        codigo = ""
        mensagem = ""

        if isinstance(corpo, dict):
            codigo = corpo.get("code") or ""
            mensagem = corpo.get("message") or corpo.get("erro") or ""

        nivel = (
            logging.ERROR
            if resposta.status_code >= 500
            else logging.WARNING
        )

        logger.log(
            nivel,
            "%s %s -> %s | ip=%s | code=%s | msg=%s | ua=%s",
            request.method,
            request.full_path.rstrip("?"),
            resposta.status_code,
            _ip_requisicao(),
            codigo or "-",
            mensagem or "-",
            (request.headers.get("User-Agent") or "")[:120]
        )

        return resposta

    # Registro das rotas
    register_routes(app)

    return app
