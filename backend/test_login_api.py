from getpass import getpass

from app import create_app


def main():
    app = create_app()
    app.config["TESTING"] = True

    with app.test_client() as client:

        csrf = client.get(
            "/api/v1/auth/csrf"
        ).json["csrf_token"]

        username = input("Login AD: ").strip()
        password = getpass("Senha AD: ")

        resposta = client.post(
            "/api/v1/auth/login",
            json={
                "username": username,
                "password": password
            },
            headers={"X-CSRFToken": csrf}
        )

        print("\nRESULTADO DO LOGIN")
        print("HTTP:", resposta.status_code)
        print("Resposta:", resposta.json)

        if resposta.status_code == 200:

            print("\nTESTE DA SESSÃO")
            me = client.get("/api/v1/auth/me")
            print("HTTP:", me.status_code)
            print("Resposta:", me.json)

            print("\nTESTE DE LOGOUT")
            logout = client.post(
                "/api/v1/auth/logout",
                headers={"X-CSRFToken": csrf}
            )
            print("HTTP:", logout.status_code)
            print("Resposta:", logout.json)

            print("\nTESTE APÓS LOGOUT")
            me = client.get("/api/v1/auth/me")
            print("HTTP:", me.status_code)
            print("Resposta:", me.json)


if __name__ == "__main__":
    main()
