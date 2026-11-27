import uuid
from unittest.mock import patch

from app import create_app
from app.extensions import db
from app.models import Usuario


def main():
    app = create_app()
    app.config["TESTING"] = True

    login_teste = f"teste.inativo.{uuid.uuid4().hex[:8]}"

    dados_ad = {
        "login": login_teste,
        "nome": "Usuario Teste Inativo",
        "email": "teste.inativo@witmarsum.coop.br",
        "upn": f"{login_teste}@witmarsum.interno",
        "dn": "CN=Usuario Teste,DC=witmarsum,DC=interno"
    }

    usuario_id = None

    try:
        # 1. Criar usuário fictício inativo
        with app.app_context():
            usuario = Usuario(
                login_ad=login_teste,
                nome="Usuario Teste Inativo",
                email=dados_ad["email"],
                ativo=False
            )

            db.session.add(usuario)
            db.session.commit()

            usuario_id = usuario.id

            print("\n1. USUÁRIO DE TESTE CRIADO")
            print("ID:", usuario_id)
            print("Login:", usuario.login_ad)
            print("Ativo:", usuario.ativo)

        # 2. Simular autenticação válida no AD
        with app.test_client() as client:
            csrf = client.get(
                "/api/v1/auth/csrf"
            ).json["csrf_token"]

            with patch(
                "app.routes.auth.authenticate_ldap",
                return_value=dados_ad
            ):
                resposta = client.post(
                    "/api/v1/auth/login",
                    json={
                        "username": login_teste,
                        "password": "senha-simulada"
                    },
                    headers={"X-CSRFToken": csrf}
                )

            print("\n2. TENTATIVA DE LOGIN")
            print("HTTP:", resposta.status_code)
            print("Resposta:", resposta.json)

            # 3. Verificar que não foi criada sessão
            resposta_me = client.get("/api/v1/auth/me")

            print("\n3. VERIFICAÇÃO DA SESSÃO")
            print("HTTP:", resposta_me.status_code)
            print("Resposta:", resposta_me.json)

            assert resposta.status_code == 403, (
                "ERRO: usuário inativo não foi bloqueado!"
            )

            assert resposta_me.status_code == 401, (
                "ERRO: foi criada uma sessão para usuário inativo!"
            )

            print("\nRESULTADO: TESTE APROVADO")

    finally:
        # 4. Remover usuário fictício
        if usuario_id is not None:
            with app.app_context():
                usuario = db.session.get(Usuario, usuario_id)

                if usuario:
                    db.session.delete(usuario)
                    db.session.commit()

                print("\n4. LIMPEZA")
                print("Usuário fictício removido do PostgreSQL.")


if __name__ == "__main__":
    main()
