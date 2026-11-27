import json
import getpass
import urllib.request
import urllib.error
import http.cookiejar

BASE = "http://127.0.0.1:8001"
ARQUIVO_COOKIES = "cookies.txt"

cookies = http.cookiejar.MozillaCookieJar(ARQUIVO_COOKIES)

opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(cookies)
)

try:
    # Obter CSRF
    req = urllib.request.Request(
        f"{BASE}/api/v1/auth/csrf"
    )

    with opener.open(req) as resposta:
        csrf = json.loads(resposta.read())["csrf_token"]

    # Credenciais
    username = input("Login do AD: ").strip()
    password = getpass.getpass("Senha do AD: ")

    dados = json.dumps({
        "username": username,
        "password": password
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{BASE}/api/v1/auth/login",
        data=dados,
        headers={
            "Content-Type": "application/json",
            "X-CSRFToken": csrf
        },
        method="POST"
    )

    with opener.open(req) as resposta:
        resultado = json.loads(resposta.read())

    cookies.save(
        ignore_discard=True,
        ignore_expires=True
    )

    print("\nResultado:")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))

    if resultado.get("success"):
        print("\nSessão salva com sucesso em cookies.txt")

except urllib.error.HTTPError as erro:
    print(f"\nErro HTTP {erro.code}:")
    print(erro.read().decode("utf-8", errors="replace"))

except Exception as erro:
    print(f"\nErro: {erro}")

finally:
    password = None
