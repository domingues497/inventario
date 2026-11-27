import getpass
import requests

BASE_URL = "http://127.0.0.1:8001"

sessao = requests.Session()

print("\n========== AUTENTICAÇÃO ==========")

username = input("Login AD: ").strip()
password = getpass.getpass("Senha AD: ")

# 1. Obter CSRF
resposta = sessao.get(
    f"{BASE_URL}/api/v1/auth/csrf"
)

print("CSRF HTTP:", resposta.status_code)

if resposta.status_code != 200:
    print("Não foi possível obter o token CSRF.")
    raise SystemExit(1)

csrf = resposta.json()["csrf_token"]

headers = {
    "X-CSRFToken": csrf
}

# 2. Login LDAP
resposta = sessao.post(
    f"{BASE_URL}/api/v1/auth/login",
    json={
        "username": username,
        "password": password
    },
    headers=headers
)

print("LOGIN HTTP:", resposta.status_code)
print("Resposta:", resposta.json())

password = None

if resposta.status_code != 200:
    print("\nFalha na autenticação. Testes interrompidos.")
    raise SystemExit(1)

# 3. Conferir usuário autenticado
print("\n========== USUÁRIO AUTENTICADO ==========")

resposta = sessao.get(
    f"{BASE_URL}/api/v1/auth/me"
)

print("HTTP:", resposta.status_code)
print("Resposta:", resposta.json())

# 4. Listar setores
print("\n========== LISTAR SETORES ==========")

resposta = sessao.get(
    f"{BASE_URL}/api/v1/setores"
)

print("HTTP:", resposta.status_code)
print("Resposta:", resposta.json())

# 5. Consultar GERAL
print("\n========== CONSULTAR SETOR GERAL ==========")

resposta = sessao.get(
    f"{BASE_URL}/api/v1/setores/7"
)

print("HTTP:", resposta.status_code)
print("Resposta:", resposta.json())

# 6. Tentar criar setor
print("\n========== TENTAR CRIAR SETOR ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/setores",
    json={
        "codigo": "TESTE-HTTP-GESTOR",
        "nome": "Teste HTTP Gestor"
    },
    headers=headers
)

print("HTTP:", resposta.status_code)
print("Resposta:", resposta.json())

# 7. Tentar editar setor de teste
print("\n========== TENTAR EDITAR SETOR ==========")

resposta = sessao.put(
    f"{BASE_URL}/api/v1/setores/8",
    json={
        "nome": "Tentativa de alteração HTTP"
    },
    headers=headers
)

print("HTTP:", resposta.status_code)
print("Resposta:", resposta.json())

# 8. Tentar alterar status
print("\n========== TENTAR ALTERAR STATUS ==========")

resposta = sessao.patch(
    f"{BASE_URL}/api/v1/setores/8/status",
    json={
        "ativo": True
    },
    headers=headers
)

print("HTTP:", resposta.status_code)
print("Resposta:", resposta.json())

# 9. Logout
print("\n========== ENCERRAR SESSÃO ==========")

resposta = sessao.post(
    f"{BASE_URL}/api/v1/auth/logout",
    headers=headers
)

print("HTTP:", resposta.status_code)
print("Resposta:", resposta.json())

print("\n========== TESTES CONCLUÍDOS ==========")
