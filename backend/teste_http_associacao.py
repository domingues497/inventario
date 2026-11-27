import getpass
import requests

BASE_URL = "http://127.0.0.1:8001"

sessao = requests.Session()

print("\n========== AUTENTICAÇÃO ==========")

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
print(resposta.json())

if resposta.status_code != 200:
    raise SystemExit("Falha no login.")

print("\n========== LISTAR SETORES DO INVENTÁRIO 7 ==========")

resposta = sessao.get(
    f"{BASE_URL}/api/v1/inventarios/7/setores"
)

print("HTTP:", resposta.status_code)
print(resposta.json())

print("\n========== TENTAR ASSOCIAR SETOR 8 NOVAMENTE ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/inventarios/7/setores",
    json={"setor_ids": [8]},
    headers=headers
)

print("HTTP:", resposta.status_code)
print(resposta.json())

print("\n========== DESASSOCIAR SETOR 8 ==========")

resposta = sessao.delete(
    f"{BASE_URL}/api/v1/inventarios/7/setores/8",
    headers=headers
)

print("HTTP:", resposta.status_code)
print(resposta.json())

print("\n========== CONSULTAR APÓS DESASSOCIAÇÃO ==========")

resposta = sessao.get(
    f"{BASE_URL}/api/v1/inventarios/7/setores"
)

print("HTTP:", resposta.status_code)
print(resposta.json())

print("\n========== REATIVAR SETOR 8 ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/inventarios/7/setores",
    json={"setor_ids": [8]},
    headers=headers
)

print("HTTP:", resposta.status_code)
print(resposta.json())

print("\n========== TESTAR BLOQUEIO DO INVENTÁRIO 6 ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/inventarios/6/setores",
    json={"setor_ids": [8]},
    headers=headers
)

print("ASSOCIAÇÃO:", resposta.status_code)
print(resposta.json())

resposta = sessao.delete(
    f"{BASE_URL}/api/v1/inventarios/6/setores/7",
    headers=headers
)

print("DESASSOCIAÇÃO:", resposta.status_code)
print(resposta.json())

print("\n========== LOGOUT ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/auth/logout",
    headers=headers
)

print("HTTP:", resposta.status_code)
print(resposta.json())

print("\n========== TESTES CONCLUÍDOS ==========")
