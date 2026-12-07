from app.routes.dashboard import dashboard_bp
from app.routes.health import health_bp
from app.routes.auth import auth_bp
from app.routes.inventarios import inventarios_bp
from app.routes.setores import setores_bp
from app.routes.inventario_importacoes import inventario_importacoes_bp
from app.routes.contagens import contagens_bp
from app.routes.operacional import operacional_bp
from app.routes.relatorios import relatorios_bp
from app.routes.coletas import coletas_bp
from app.routes.usuarios import usuarios_bp
from app.routes.cofre import cofre_bp
from app.routes.sessoes import sessoes_bp


def register_routes(app):

    app.register_blueprint(
        health_bp,
        url_prefix="/api/v1"
    )

    app.register_blueprint(
        auth_bp,
        url_prefix="/api/v1/auth"
    )

    app.register_blueprint(
        inventarios_bp,
        url_prefix="/api/v1/inventarios"
    )

    app.register_blueprint(
        setores_bp,
        url_prefix="/api/v1/setores"
    )

    app.register_blueprint(
        inventario_importacoes_bp,
        url_prefix="/api/v1/inventarios"
    )

    app.register_blueprint(
        contagens_bp,
        url_prefix="/api/v1/contagens"
    )

    app.register_blueprint(
        operacional_bp,
        url_prefix="/api/v1/operacional"
    )

    app.register_blueprint(
        relatorios_bp,
        url_prefix="/api/v1/relatorios"
    )

    app.register_blueprint(
        coletas_bp,
        url_prefix="/api/v1/coletas"
    )

    app.register_blueprint(
        usuarios_bp,
        url_prefix="/api/v1/usuarios"
    )

    app.register_blueprint(
        cofre_bp,
        url_prefix="/api/v1/cofre"
    )

    app.register_blueprint(
        sessoes_bp,
        url_prefix="/api/v1/sessoes"
    )

    app.register_blueprint(
        dashboard_bp,
        url_prefix="/api/v1/dashboard"
    )
