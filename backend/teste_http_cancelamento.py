import getpass
import requests

BASE_URL = "http://127.0.0.1:8001"

sessao = requests.Session()

print("\n========== AUTENTICAÇÃO AD ==========")

username = input("Login AD: ").strip()
password = getpass.getpass("Senha AD: ")

resposta = sessao.get(f"{BASE_URL}/api/v1/auth/csrf")
print("CSRF:", resposta.status_code)

if resposta.status_code != 200:
    raise SystemExit("Falha ao obter CSRF.")

csrf = resposta.json()["csrf_token"]
headers = {"X-CSRFToken": csrf}

resposta = sessao.post(
    f"{BASE_URL}/api/v1/auth/login",
    json={"username": username, "password": password},
    headers=headers
)

password = None

print("LOGIN:", resposta.status_code)

if resposta.status_code != 200:
    print(resposta.text)
    raise SystemExit("Falha no login.")

print("\n========== CRIAR INVENTÁRIO DE TESTE ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/inventarios",
    json={
        "codigo": "TESTE-CANCELAMENTO-HTTP-001",
        "descricao": "Teste HTTP de cancelamento",
        "observacao": "Registro temporário para validação da API."
    },
    headers=headers
)

print("HTTP:", resposta.status_code)
print(resposta.json())

if resposta.status_code != 201:
    raise SystemExit("Falha ao criar inventário.")

inventario_id = resposta.json()["inventario"]["id"]

print("ID DO INVENTÁRIO:", inventario_id)

print("\n========== TESTAR JUSTIFICATIVA VAZIA ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/inventarios/{inventario_id}/cancelar",
    json={"justificativa": "   "},
    headers=headers
)

print("HTTP:", resposta.status_code)
print(resposta.json())

if resposta.status_code != 400:
    raise SystemExit("ERRO: justificativa vazia não foi bloqueada.")

print("\n========== CANCELAR INVENTÁRIO ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/inventarios/{inventario_id}/cancelar",
    json={
        "justificativa": "Teste HTTP de cancelamento autorizado."
    },
    headers=headers
)

print("HTTP:", resposta.status_code)
print(resposta.json())

if resposta.status_code != 200:
    raise SystemExit("Falha no cancelamento HTTP.")

inventario = resposta.json()["inventario"]

if inventario["status"] != "CANCELADO":
    raise SystemExit("Status final inesperado.")

print("\n========== LOGOUT ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/auth/logout",
    headers=headers
)

print("HTTP:", resposta.status_code)
print(resposta.json())

print("\nTESTE HTTP CONCLUÍDO COM SUCESSO.")
print("Inventário criado:", inventario_id)
