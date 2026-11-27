from getpass import getpass

from app import create_app
from app.services.ldap_service import authenticate_ldap


def main():
    app = create_app()

    username = input("Login AD: ").strip()
    password = getpass("Senha AD: ")

    with app.app_context():
        usuario = authenticate_ldap(username, password)

        if not usuario:
            print("\nAUTENTICAÇÃO LDAP: NÃO VALIDADA")
            return

        print("\nAUTENTICAÇÃO LDAP: SUCESSO")
        print("Login:", usuario["login"])
        print("Nome:", usuario["nome"])
        print("E-mail:", usuario["email"] or "Não informado")
        print("UPN:", usuario["upn"])
        print("DN:", usuario["dn"])


if __name__ == "__main__":
    main()
