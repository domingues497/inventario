import base64

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from flask import current_app

# Salt fixo usado apenas quando COFRE_KEY não é uma chave Fernet pronta.
# A segurança continua vindo da entropia da COFRE_KEY.
_SALT = b"inventario-witmarsum-cofre-v1"


def _derivar_chave(segredo):
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=_SALT,
        iterations=200_000
    )

    return base64.urlsafe_b64encode(kdf.derive(segredo.encode("utf-8")))


def _obter_fernet():
    # A COFRE_KEY tem prioridade. Quando não é definida, a chave é
    # derivada do SECRET_KEY da aplicação (que sempre existe, pois é
    # exigido no login). Assim o cofre funciona em qualquer ambiente.
    chave = (
        current_app.config.get("COFRE_KEY")
        or current_app.config.get("SECRET_KEY")
    )

    if not chave:
        raise RuntimeError(
            "COFRE_KEY/SECRET_KEY não configuradas. Defina a variável de "
            "ambiente COFRE_KEY com uma chave Fernet."
        )

    try:
        # Aceita uma chave Fernet pronta (44 caracteres base64).
        return Fernet(chave.encode("utf-8"))

    except (ValueError, TypeError):
        # Aceita também uma senha livre, derivando a chave com PBKDF2.
        return Fernet(_derivar_chave(chave))


def cifrar(texto):
    return _obter_fernet().encrypt(texto.encode("utf-8")).decode("utf-8")


def decifrar(token):
    try:
        return (
            _obter_fernet()
            .decrypt(token.encode("utf-8"))
            .decode("utf-8")
        )

    except (InvalidToken, ValueError, TypeError, AttributeError):
        return None


def gerar_chave():
    return Fernet.generate_key().decode("utf-8")
