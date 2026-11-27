import logging

from flask import current_app
from ldap3 import (
    Server,
    Connection,
    NONE,
    SIMPLE,
    SUBTREE
)
from ldap3.core.exceptions import LDAPException
from ldap3.utils.conv import escape_filter_chars


logger = logging.getLogger(__name__)


def authenticate_ldap(username, password):
    """
    Autentica um usuário no Active Directory.

    Utiliza o login informado para montar o UPN:
    usuario@witmarsum.interno

    Retorna os dados do usuário quando autenticado.
    Retorna None quando as credenciais são inválidas.
    """

    username = (username or "").strip()

    if not username or not password:
        return None

    server = Server(
        host=current_app.config["LDAP_SERVER"],
        port=current_app.config["LDAP_PORT"],
        use_ssl=current_app.config["LDAP_USE_SSL"],
        get_info=NONE,
        connect_timeout=current_app.config["LDAP_CONNECT_TIMEOUT"]
    )

    domain = current_app.config["LDAP_DOMAIN"]
    base_dn = current_app.config["LDAP_BASE_DN"]

    user_upn = f"{username}@{domain}"

    connection = None

    try:
        connection = Connection(
            server,
            user=user_upn,
            password=password,
            authentication=SIMPLE,
            auto_bind=True,
            receive_timeout=5
        )

        search_filter = (
            f"(sAMAccountName={escape_filter_chars(username)})"
        )

        found = connection.search(
            search_base=base_dn,
            search_filter=search_filter,
            search_scope=SUBTREE,
            attributes=[
                "sAMAccountName",
                "displayName",
                "mail",
                "userPrincipalName"
            ],
            size_limit=2
        )

        if not found or len(connection.entries) != 1:
            logger.warning(
                "Usuário autenticado, mas não localizado de forma única no AD."
            )
            return None

        entry = connection.entries[0]
        attributes = entry.entry_attributes_as_dict

        def get_attribute(name):
            values = attributes.get(name, [])
            return str(values[0]) if values else None

        return {
            "login": get_attribute("sAMAccountName"),
            "nome": get_attribute("displayName") or username,
            "email": get_attribute("mail"),
            "upn": get_attribute("userPrincipalName"),
            "dn": entry.entry_dn
        }

    except LDAPException:
        logger.warning(
            "Falha na autenticação ou consulta LDAP para o login informado."
        )
        return None

    except Exception:
        logger.exception("Erro inesperado na integração LDAP.")
        raise

    finally:
        if connection is not None:
            connection.unbind()
