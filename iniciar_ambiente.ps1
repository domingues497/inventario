#Requires -Version 5.1
<#
    Inicia o ambiente local do Inventario Witmarsum no Windows.

      Backend  (Flask) : http://127.0.0.1:8001
      Frontend (Vite)  : http://localhost:5173

    Uso:
      .\iniciar_ambiente.ps1
      .\iniciar_ambiente.ps1 -SemNavegador

    O script e idempotente: cria backend\.venv e frontend\node_modules
    apenas quando estiverem ausentes.
#>
[CmdletBinding()]
param(
    [switch]$SemNavegador
)

$ErrorActionPreference = 'Stop'

$Raiz        = $PSScriptRoot
$Backend     = Join-Path $Raiz 'backend'
$Frontend    = Join-Path $Raiz 'frontend'
$PythonExe   = Join-Path $Backend '.venv\Scripts\python.exe'
$Requisitos  = Join-Path $Backend 'requirements.txt'
$NodeModules = Join-Path $Frontend 'node_modules'
$EnvFile     = Join-Path $Backend '.env'

$UrlBackend  = 'http://127.0.0.1:8001/api/v1/health'
$UrlFrontend = 'http://localhost:5173'

function Escrever($texto, $cor) {
    Write-Host $texto -ForegroundColor $cor
}

Escrever '==========================================' 'Cyan'
Escrever ' INVENTARIO WITMARSUM - AMBIENTE LOCAL' 'Cyan'
Escrever '==========================================' 'Cyan'
Write-Host ''

# ---- Validacoes basicas ----
if (-not (Test-Path $Backend)) {
    Escrever '[ERRO] Pasta backend nao encontrada.' 'Red'
    exit 1
}

if (-not (Test-Path $Frontend)) {
    Escrever '[ERRO] Pasta frontend nao encontrada.' 'Red'
    exit 1
}

if (-not (Test-Path $EnvFile)) {
    Escrever '[AVISO] backend\.env nao encontrado. Sem DATABASE_URL o backend falha.' 'Yellow'
}

# ---- Dependencias do backend ----
if (-not (Test-Path $PythonExe)) {
    Escrever '[1/4] Ambiente virtual ausente. Criando backend\.venv...' 'Cyan'

    $criador = if (Get-Command py -ErrorAction SilentlyContinue) { 'py' } else { 'python' }

    Push-Location $Backend
    try {
        & $criador -m venv .venv
        & $PythonExe -m pip install --upgrade pip
        & $PythonExe -m pip install -r $Requisitos
    } finally {
        Pop-Location
    }

    if (-not (Test-Path $PythonExe)) {
        Escrever '[ERRO] Falha ao criar o ambiente virtual do backend.' 'Red'
        exit 1
    }
} else {
    Escrever '[1/4] Ambiente virtual do backend OK.' 'Green'
}

# ---- Dependencias do frontend ----
if (-not (Test-Path $NodeModules)) {
    Escrever '[2/4] node_modules ausente. Executando npm install...' 'Cyan'

    Push-Location $Frontend
    try {
        npm install
    } finally {
        Pop-Location
    }
} else {
    Escrever '[2/4] Dependencias do frontend OK.' 'Green'
}

# ---- Backend em janela propria ----
Escrever '[3/4] Iniciando backend em nova janela (porta 8001)...' 'Cyan'

$comandoBackend = "`$Host.UI.RawUI.WindowTitle='Inventario - Backend (8001)'; & '.\.venv\Scripts\python.exe' run.py"

Start-Process -FilePath 'powershell.exe' `
    -WorkingDirectory $Backend `
    -ArgumentList @('-NoExit', '-Command', $comandoBackend)

# ---- Frontend em janela propria ----
Escrever '[4/4] Iniciando frontend em nova janela (porta 5173)...' 'Cyan'

$comandoFrontend = "`$Host.UI.RawUI.WindowTitle='Inventario - Frontend (5173)'; npm run dev"

Start-Process -FilePath 'powershell.exe' `
    -WorkingDirectory $Frontend `
    -ArgumentList @('-NoExit', '-Command', $comandoFrontend)

# ---- Aguarda os servidores abrirem as portas ----
function Esperar-Porta([int]$porta, [int]$segundos) {
    $tentativas = $segundos * 2

    for ($i = 0; $i -lt $tentativas; $i++) {
        if (Get-NetTCPConnection -LocalPort $porta -State Listen -ErrorAction SilentlyContinue) {
            return $true
        }

        Start-Sleep -Milliseconds 500
    }

    return $false
}

Write-Host ''
Escrever 'Aguardando os servidores subirem...' 'Cyan'

$backendOk  = Esperar-Porta -porta 8001 -segundos 30
$frontendOk = Esperar-Porta -porta 5173 -segundos 30

# ---- Diagnostico do banco (informativo, nao bloqueante) ----
$bancoOk = $false

if ($backendOk) {
    try {
        $resp = Invoke-WebRequest -Uri $UrlBackend -UseBasicParsing -TimeoutSec 5
        $bancoOk = ($resp.StatusCode -eq 200)
    } catch {
        $bancoOk = $false
    }
}

# ---- Resumo ----
Write-Host ''
Escrever '==========================================' 'Cyan'

if ($backendOk) {
    Escrever '[ OK ] Backend  : http://127.0.0.1:8001' 'Green'
} else {
    Escrever '[ERRO] Backend nao abriu a porta 8001.' 'Red'
    Escrever '       Verifique a janela "Inventario - Backend (8001)".' 'Yellow'
}

if ($frontendOk) {
    Escrever '[ OK ] Frontend : http://localhost:5173' 'Green'
} else {
    Escrever '[AVISO] Frontend nao abriu a porta 5173.' 'Yellow'
    Escrever '        O Vite pode levar alguns segundos. Veja a janela do frontend.' 'Yellow'
}

if ($backendOk) {
    if ($bancoOk) {
        Escrever '[ OK ] Banco de dados conectado.' 'Green'
    } else {
        Escrever '[AVISO] API no ar, mas /health nao respondeu em 5s.' 'Yellow'
        Escrever '        Verifique DATABASE_URL em backend\.env (banco inacessivel).' 'Yellow'
    }
}

Escrever '==========================================' 'Cyan'
Write-Host ''
Write-Host 'Para encerrar: feche as janelas "Inventario - Backend" e'
Write-Host '"Inventario - Frontend" ou use Ctrl+C em cada uma.'
Write-Host ''

if (-not $SemNavegador) {
    Start-Process $UrlFrontend
}

if ($backendOk -and $frontendOk) {
    exit 0
}

exit 1
