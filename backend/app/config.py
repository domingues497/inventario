import os

from dotenv import load_dotenv

load_dotenv()


def env_bool(name, default=False):
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip().lower() in ("1", "true", "yes", "on")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False

    # Pool de conexões: vários operadores gravando ao mesmo tempo.
    # pool_pre_ping evita erros de gravação por conexões ociosas
    # derrubadas pelo servidor/ firewall.
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 1800,
        "pool_size": 10,
        "max_overflow": 20,
        "pool_timeout": 30
    }

    # Active Directory / LDAP
    LDAP_SERVER = os.getenv("LDAP_SERVER", "172.24.100.100")
    LDAP_PORT = int(os.getenv("LDAP_PORT", "389"))
    LDAP_DOMAIN = os.getenv(
        "LDAP_DOMAIN",
        "witmarsum.interno"
    )
    LDAP_BASE_DN = os.getenv(
        "LDAP_BASE_DN",
        "DC=witmarsum,DC=interno"
    )
    LDAP_USE_SSL = False
    LDAP_CONNECT_TIMEOUT = 5

    # Sessões.
    # O cookie NÃO é permanente: vale enquanto o navegador estiver
    # aberto. A validade real é controlada pela tabela
    # inventario.usuario_sessoes (login único).
    SESSION_COOKIE_NAME = "inventario_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = env_bool(
        "SESSION_COOKIE_SECURE",
        False
    )
    SESSION_COOKIE_SAMESITE = "Lax"

    # Tempo (segundos) sem heartbeat até considerar a sessão abandonada
    # (navegador fechado sem logout), liberando o login em outro
    # dispositivo. Deve ser maior que o intervalo de heartbeat do front.
    SESSION_STALE_SECONDS = int(os.getenv("SESSION_STALE_SECONDS", "150"))

    # Tempo (segundos) de inatividade até a sessão expirar. Só ações
    # reais no sistema renovam esse tempo — o heartbeat automático NÃO
    # conta. Padrão: 120 minutos.
    SESSION_IDLE_SECONDS = int(
        os.getenv("SESSION_IDLE_SECONDS", "7200")
    )

    # Intervalo mínimo (segundos) entre gravações da atividade no banco,
    # para não escrever a cada requisição.
    SESSION_ACTIVITY_THROTTLE = int(
        os.getenv("SESSION_ACTIVITY_THROTTLE", "30")
    )

    # Proteção CSRF
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    WTF_CSRF_SSL_STRICT = True

    # Chave usada para cifrar as senhas do cofre.
    # Gere uma com:
    # python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    COFRE_KEY = os.getenv("COFRE_KEY")

    # SMTP usado para enviar o arquivo da coleta por e-mail.
    SMTP_HOST = os.getenv("SMTP_HOST")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
    SMTP_FROM = os.getenv("SMTP_FROM") or os.getenv("SMTP_USERNAME")
    # Destinatários separados por vírgula. Quando vazio, envia para o
    # próprio remetente (SMTP_FROM).
    SMTP_TO = os.getenv("SMTP_TO", "")
    SMTP_TIMEOUT = int(os.getenv("SMTP_TIMEOUT", "30"))
