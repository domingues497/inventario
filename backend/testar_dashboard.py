import getpass
import requests
import json

BASE_URL = "http://127.0.0.1:8001/api/v1"

sessao = requests.Session()

try:
    # Obtém o token CSRF e o cookie inicial
    resposta = sessao.get(f"{BASE_URL}/auth/csrf", timeout=15)
    resposta.raise_for_status()

    csrf_token = resposta.json()["csrf_token"]

    print("\nAutenticação no Inventário Witmarsum")
    usuario = input("Login: ").strip()
    senha = getpass.getpass("Senha: ")

    # Realiza o login
    resposta = sessao.post(
        f"{BASE_URL}/auth/login",
        json={
            "username": usuario,
            "password": senha
        },
        headers={"X-CSRFToken": csrf_token},
        timeout=30
    )

    senha = None

    print("\nResultado do login:", resposta.status_code)
    print(resposta.text)

    if resposta.status_code != 200:
        raise SystemExit("\nNão foi possível autenticar. Teste interrompido.")

    # Consulta o Dashboard usando o cookie da sessão
    resposta = sessao.get(
        f"{BASE_URL}/dashboard",
        timeout=60
    )

    print("\nResultado do Dashboard:", resposta.status_code)
    print(json.dumps(resposta.json(), indent=4, ensure_ascii=False))

except requests.RequestException as erro:
    print("\nErro de comunicação com a API:", erro)

except (ValueError, KeyError) as erro:
    print("\nErro ao interpretar a resposta:", erro)
