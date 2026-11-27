# Inventário Witmarsum

Sistema web para gestão de inventários físicos, integração de catálogo de produtos, registro de leituras por setor e acompanhamento de contagens.

> **Situação do projeto:** backend Flask e PostgreSQL implementados em parte; autenticação, controle de acesso, inventários, setores, importação de catálogo e dashboard já possuem estrutura. A interface de primeira contagem e os relatórios ainda precisam ser desenvolvidos e testados de ponta a ponta.

## 1. Objetivo

Centralizar o processo de inventário físico, permitindo:

- Criar e administrar inventários.
- Associar setores a cada inventário.
- Importar o catálogo de produtos do Oracle/Viasoft para o PostgreSQL.
- Controlar usuários, permissões e escopos de acesso.
- Registrar leituras físicas de produtos por setor.
- Executar primeira contagem e recontagens.
- Consultar resultados e gerar relatórios.

## 2. Arquitetura

O projeto é dividido em frontend e backend:

| Camada | Tecnologia | Responsabilidade |
|---|---|---|
| Frontend | React 19, TypeScript, Vite | Interface web |
| Componentes | Ant Design 6, Lucide React | Componentes e ícones |
| Rotas frontend | React Router 7 | Navegação |
| HTTP | Axios | Comunicação com API |
| Backend | Python / Flask 3 | API REST |
| ORM | SQLAlchemy 2 / Flask-SQLAlchemy | Persistência |
| Migrações | Flask-Migrate / Alembic | Evolução do banco |
| Banco operacional | PostgreSQL | Usuários, inventários, setores, leituras e auditoria |
| Banco de origem | Oracle Viasoft | Catálogo de produtos |
| Autenticação | Flask-Login + sessão | Sessão do usuário |
| Proteção | Flask-WTF CSRF | Proteção contra CSRF |
| Diretório corporativo | LDAP | Integração de autenticação, conforme configuração |
| Produção Linux | Gunicorn | Servidor WSGI |

### Fluxo geral

1. O frontend React chama a API em `/api/v1`.
2. O backend Flask valida sessão, CSRF, permissão funcional e escopo operacional.
3. O PostgreSQL armazena os dados operacionais.
4. A integração Oracle consulta o catálogo do schema `VIASOFT`.
5. O dashboard consulta dados do PostgreSQL e apresenta indicadores.

## 3. Estrutura do repositório

```text
inventario-witmarsum/
├── backend/
│   ├── app/
│   │   ├── database/       # Conexões Oracle
│   │   ├── models/         # Modelos SQLAlchemy
│   │   ├── routes/         # Endpoints da API
│   │   ├── services/       # Regras de negócio
│   │   └── workers/        # Rotinas de processamento
│   ├── migrations/         # Migrações Alembic
│   ├── requirements.txt
│   └── run.py
├── deploy/
│   └── scripts e artefatos de implantação
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── services/
│   │   └── types/
│   ├── package.json
│   └── vite.config.ts
├── iniciar_ambiente.sh
└── reiniciar_sistema.sh
```

Os arquivos `.bkp`, `.bak` e semelhantes são cópias de segurança de desenvolvimento; não devem ser tratados como arquivos ativos da aplicação.

## 4. Módulos existentes

### 4.1 Autenticação

Rotas disponíveis:

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/api/v1/auth/csrf` | Obter token CSRF |
| POST | `/api/v1/auth/login` | Autenticar usuário |
| GET | `/api/v1/auth/me` | Consultar usuário autenticado |
| POST | `/api/v1/auth/logout` | Encerrar sessão |

A autenticação utiliza sessão por cookie. O frontend mantém o token CSRF em memória e o envia automaticamente nas operações de escrita.

### 4.2 Saúde da aplicação

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/api/v1/health` | Verificar aplicação e conexão com o banco |

Resposta observada no ambiente Linux:

```json
{
  "database": "connected",
  "status": "ok"
}
```

### 4.3 Dashboard

| Método | Endpoint | Permissão |
|---|---|---|
| GET | `/api/v1/dashboard` | `inventario.visualizar` |

O dashboard possui indicadores e gráficos de evolução mensal e inventários por situação. A interface do dashboard foi implementada e aprovada visualmente durante o desenvolvimento.

### 4.4 Inventários

Prefixo: `/api/v1/inventarios`

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/` | Listar inventários com acesso integral |
| GET | `/<inventario_id>` | Consultar inventário |
| POST | `/` | Criar inventário |
| PUT | `/<inventario_id>` | Editar inventário |
| POST | `/<inventario_id>/abrir` | Abrir inventário |
| POST | `/<inventario_id>/finalizar` | Finalizar inventário |
| GET | `/<inventario_id>/setores` | Listar setores associados |
| POST | `/<inventario_id>/setores` | Associar setores |
| DELETE | `/<inventario_id>/setores/<setor_id>` | Remover associação |
| POST | `/<inventario_id>/cancelar` | Cancelar inventário |

Regras conhecidas:

- A edição é permitida enquanto o inventário está em RASCUNHO.
- A abertura exige importação Oracle concluída e pelo menos um setor ativo associado.
- A finalização existente exige que o inventário esteja ABERTO.
- Quando a criação não recebe setores, o serviço associa o setor GERAL.
- A listagem geral atual considera escopos GLOBAL e INVENTARIO; usuários com escopo SETOR não recebem acesso integral à listagem.

### 4.5 Setores

Prefixo: `/api/v1/setores`

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/` | Listar setores |
| GET | `/<setor_id>` | Consultar setor |
| POST | `/` | Criar setor |
| PUT | `/<setor_id>` | Editar setor |
| PATCH | `/<setor_id>/status` | Alterar situação |

Permissões utilizadas incluem `setores.visualizar` e `setores.gerenciar`.

### 4.6 Importação do catálogo Oracle

Prefixo: `/api/v1/inventarios`

| Método | Endpoint | Finalidade |
|---|---|---|
| POST | `/<inventario_id>/importacao` | Iniciar importação |
| GET | `/<inventario_id>/importacao` | Consultar importação |

A consulta de origem está implementada para o schema `VIASOFT`, usando tabelas `ITEMAGRO`, `ITEMAGRO_U` e `ITEMGRUPO`. O catálogo contempla código Oracle, código Coopera, código Veloz, código de barras, descrição, unidade e grupo.

A conexão Oracle utiliza o driver `oracledb` em Thin Mode, conforme documentação do código. A disponibilidade da rede corporativa e das credenciais Oracle é necessária para testar a integração.

### 4.7 Contagens

Prefixo: `/api/v1/contagens`

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/<inventario_id>/setores/<setor_id>/contagens/primeira` | Consultar primeira contagem existente |
| POST | `/<inventario_id>/setores/<setor_id>/contagens/primeira` | Iniciar primeira contagem |
| GET | `/<inventario_id>/setores/<setor_id>/contagens/<contagem_id>` | Consultar contagem |
| POST | `/<inventario_id>/setores/<setor_id>/contagens/<contagem_id>/leituras` | Registrar leitura |
| POST | `/<inventario_id>/setores/<setor_id>/contagens/<contagem_id>/leituras/desfazer-ultima` | Desfazer última leitura |
| POST | `/<inventario_id>/setores/<setor_id>/contagens/<contagem_id>/leituras/<leitura_id>/remover` | Remover leitura específica |
| POST | `/<inventario_id>/setores/<setor_id>/contagens/<contagem_id>/finalizar` | Finalizar primeira contagem |
| GET | `/<inventario_id>/setores/<setor_id>/produtos` | Listar produtos para seleção de recontagem |
| POST | `/<inventario_id>/setores/<setor_id>/contagens/<contagem_origem_id>/recontagens` | Iniciar recontagem |
| POST | `/<inventario_id>/setores/<setor_id>/contagens/<contagem_id>/recontagem/finalizar` | Finalizar recontagem |
| POST | `/<inventario_id>/setores/<setor_id>/contagens/<contagem_id>/recontagem/cancelar` | Cancelar recontagem |

As rotas de contagem exigem permissões específicas, como `contagem.visualizar`, `contagem.executar`, `contagem.leitura_desfazer`, `contagem.leitura_remover`, `recontagem.solicitar` e `recontagem.finalizar`, além da validação de escopo.

**Atenção:** a rota de registro de leitura atualmente aceita `BARCODE` e `COOPERA` na validação da rota. O serviço interno também conhece `VELOZ`, mas a rota não o libera atualmente.

## 5. Regras de negócio confirmadas

### 5.1 Escopos de acesso

| Escopo | Abrangência |
|---|---|
| GLOBAL | Todos os inventários e setores |
| INVENTARIO | Todo o inventário autorizado |
| SETOR | Somente o setor autorizado dentro do inventário |

Um escopo SETOR não concede acesso integral ao inventário. As rotas operacionais devem validar inventário e setor em conjunto.

### 5.2 Primeira contagem livre

A primeira contagem não deve carregar previamente uma lista completa de produtos para o operador marcar. O operador registra os produtos encontrados fisicamente.

Regras aprovadas:

- Cada leitura física unitária registra quantidade 1.
- Um produto aparece no resultado quando possui ao menos uma leitura ativa.
- A quantidade apresentada é a soma das leituras válidas.
- Produtos sem leitura não aparecem no relatório.
- Não criar linhas artificiais com quantidade zero.
- A mesma regra deve ser aplicada ao relatório em tela e ao TXT.
- Se o código estiver duplicado e não identificar unicamente o produto, o sistema deve solicitar a seleção do produto correto.
- A primeira contagem deve poder ser retomada quando estiver aberta.
- Uma contagem finalizada deve ser apresentada sem permitir novas leituras.

### 5.3 Produtos não cadastrados

O serviço permite, na primeira contagem, tratar código de barras desconhecido criando um produto provisório e seu vínculo de código de barras. Códigos desconhecidos dos tipos COOPERA e VELOZ são rejeitados pelo serviço.

### 5.4 Estados e validações

O serviço de primeira contagem exige inventário ABERTO e setor ativo/associado. Há controle para impedir mais de uma primeira contagem por setor e inventário.

## 6. Banco de dados

Banco PostgreSQL utilizado no ambiente Linux:

- Banco: `inventario_estoque`
- Schema operacional: `inventario`

Modelos identificados no projeto:

- `usuarios`
- `setores`
- `inventarios`
- `inventario_setores`
- `inventario_importacoes`
- `inventario_importacao_erros`
- `inventario_produtos`
- `inventario_codigos_barras`
- `inventario_contagens`
- `inventario_contagem_itens`
- `inventario_leituras`
- `inventario_recontagem_produtos`
- `inventario_auditoria`

Também existe a tabela de escopos de usuário `usuario_escopos`, referenciada pelas consultas de autorização.

As migrações estão em `backend/migrations/versions`. O projeto possui uma migração baseline para um schema existente; portanto, não presumir que um banco vazio possa ser criado apenas executando `flask db upgrade`. É necessário validar a estratégia de restauração/criação do schema e a ordem das migrações antes de montar um ambiente novo.

## 7. Configuração de ambiente

O backend lê variáveis de ambiente por `python-dotenv`. Criar `backend/.env` localmente a partir de um modelo seguro. Não versionar nem compartilhar o `.env` real.

Variáveis identificadas no código:

```dotenv
SECRET_KEY=GERAR_CHAVE_FORTE
DATABASE_URL=postgresql+psycopg://USUARIO:SENHA@HOST:5432/inventario_estoque

ORACLE_USER=
ORACLE_PASSWORD=
ORACLE_DSN=

LDAP_SERVER=172.24.100.100
LDAP_PORT=389
LDAP_DOMAIN=witmarsum.interno
LDAP_BASE_DN=DC=witmarsum,DC=interno

SESSION_COOKIE_SECURE=false
```

Atenção: ajuste `DATABASE_URL` para uma URL válida, sem espaços. Os parâmetros LDAP possuem valores padrão no código, mas devem ser ajustados para o ambiente de destino. A configuração Oracle é necessária para executar a importação do catálogo.

Nunca colocar senhas reais neste README, em commits, em chamados ou em arquivos ZIP compartilhados.

## 8. Preparação do ambiente Windows

### Pré-requisitos

Instalar no Windows:

- Python compatível com as dependências do backend.
- Node.js e npm compatíveis com a versão do Vite do projeto.
- PostgreSQL.
- Git (opcional, mas recomendado).
- Acesso de rede ao Oracle/Viasoft, quando for testar a importação.

### Backend

No PowerShell, a partir da pasta do projeto:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Criar `backend/.env` com as variáveis necessárias e os dados do PostgreSQL local.

Para iniciar em desenvolvimento:

```powershell
flask --app run run --host 127.0.0.1 --port 8001
```

O projeto `run.py` também define `app.run` na porta 8000 quando executado diretamente. O Vite está configurado para encaminhar `/api` para `127.0.0.1:8001`; por isso, no desenvolvimento local, usar a porta 8001 ou ajustar `frontend/vite.config.ts` para a porta escolhida.

### Frontend

Em outro terminal PowerShell:

```powershell
cd frontend
npm ci
npm run dev
```

Acessar o endereço informado pelo Vite, normalmente `http://localhost:5173`.

Para validar a compilação:

```powershell
npm run build
```

Para validar o backend:

```powershell
flask --app run routes
```

e:

```powershell
curl.exe -i http://127.0.0.1:8001/api/v1/health
```

### Banco de dados

O ambiente Windows precisa de um PostgreSQL com o banco e schema compatíveis. O backup do código não substitui o backup do banco. Obter um dump PostgreSQL válido do ambiente de origem e restaurá-lo em uma instância de teste, seguindo procedimento específico de backup/restauração.

Não apontar o ambiente local de testes para o banco de produção.

## 9. Execução no Linux

No ambiente Linux utilizado durante o desenvolvimento:

- Projeto: `/opt/inventario-witmarsum`
- Backend Gunicorn: `127.0.0.1:8001`
- Banco: PostgreSQL local
- Frontend: Vite durante desenvolvimento/build
- Gunicorn foi executado com dois workers no ambiente observado.

Comando de recarga utilizado no ambiente de desenvolvimento:

```bash
kill -HUP PID_DO_MASTER_GUNICORN
```

Identificar o PID atual antes de enviar sinal; não reutilizar PID antigo.

## 10. Verificações já realizadas

No ambiente Linux, durante esta etapa:

- `python -m py_compile backend/app/routes/contagens.py` executado sem erro.
- `flask --app run routes` listou a nova rota GET de consulta da primeira contagem.
- A rota GET e a rota POST compartilham o mesmo caminho, usando métodos HTTP diferentes.
- Gunicorn recebeu `HUP` e substituiu os workers.
- `GET /api/v1/health` respondeu `HTTP 200 OK`.
- Resposta do health indicou banco `connected` e status `ok`.

Esses testes comprovam registro da rota e saúde geral da API, mas ainda não comprovam o fluxo completo de contagem com usuário autenticado.

## 11. Segurança e backup

- Não compartilhar `.env`, cookies, tokens, dumps ou arquivos com credenciais.
- Usar credenciais distintas para desenvolvimento e produção.
- Criar backup do código e backup do PostgreSQL separadamente.
- Testar restauração do banco antes de considerar o backup confiável.
- Remover dados sensíveis de arquivos de teste, logs e pacotes de transferência.
- A cópia de código não inclui `node_modules` nem `.venv`; essas dependências devem ser reinstaladas no Windows.

## 12. Documentação complementar

Consultar também:

- `backend/requirements.txt`: dependências Python.
- `frontend/package.json`: dependências e comandos npm.
- `backend/migrations/`: histórico de migrações.
- `backend/app/routes/`: contratos e permissões das rotas.
- `backend/app/services/`: regras de negócio.
- `backend/app/models/`: estrutura ORM.

O documento `PENDENCIAS.md` deve ser usado como checklist de continuidade e validação do desenvolvimento.
