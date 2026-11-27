import uuid
from unittest.mock import patch

from app import create_app
from app.extensions import db
from app.models import Usuario


def main():
    app = create_app()
    app.config["TESTING"] = True

    login_teste = f"teste.sessao.{uuid.uuid4().hex[:8]}"

    dados_ad = {
        "login": login_teste,
        "nome": "Usuario Teste Sessao",
        "email": "teste.sessao@witmarsum.coop.br",
        "upn": f"{login_teste}@witmarsum.interno",
        "dn": "CN=Usuario Teste,DC=witmarsum,DC=interno"
    }

    usuario_id = None

    try:
        # 1. Criar usuário ativo
        with app.app_context():
            usuario = Usuario(
                login_ad=login_teste,
                nome="Usuario Teste Sessao",
                email=dados_ad["email"],
                ativo=True
            )

            db.session.add(usuario)
            db.session.commit()

            usuario_id = usuario.id

            print("\n1. USUÁRIO CRIADO")
            print("ID:", usuario_id)
            print("Ativo:", usuario.ativo)

        with app.test_client() as client:

            csrf = client.get(
                "/api/v1/auth/csrf"
            ).json["csrf_token"]

            # 2. Simular autenticação AD e realizar login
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

            print("\n2. LOGIN")
            print("HTTP:", resposta.status_code)

            assert resposta.status_code == 200, (
                "ERRO: usuário ativo não conseguiu entrar."
            )

            # 3. Confirmar sessão ativa
            resposta = client.get("/api/v1/auth/me")

            print("\n3. CONSULTA DA SESSÃO")
            print("HTTP:", resposta.status_code)

            assert resposta.status_code == 200, (
                "ERRO: sessão não foi mantida."
            )

            # 4. Desativar usuário no PostgreSQL
            with app.app_context():
                usuario = db.session.get(Usuario, usuario_id)
                usuario.ativo = False
                db.session.commit()

                print("\n4. USUÁRIO DESATIVADO")
                print("Ativo:", usuario.ativo)

            # 5. Reutilizar a mesma sessão
            resposta = client.get("/api/v1/auth/me")

            print("\n5. CONSULTA APÓS DESATIVAÇÃO")
            print("HTTP:", resposta.status_code)
            print("Resposta:", resposta.json)

            assert resposta.status_code == 401, (
                "ERRO: sessão de usuário inativo continuou válida!"
            )

            print("\nRESULTADO: TESTE APROVADO")

    finally:
        # 6. Limpeza
        if usuario_id is not None:
            with app.app_context():
                usuario = db.session.get(Usuario, usuario_id)

                if usuario:
                    db.session.delete(usuario)
                    db.session.commit()

                print("\n6. LIMPEZA")
                print("Usuário fictício removido.")


if __name__ == "__main__":
    main()
