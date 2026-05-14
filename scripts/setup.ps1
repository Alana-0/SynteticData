param(
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Criando ambiente virtual .venv..."
    python -m venv .venv
}

$Python = Join-Path $Root ".venv\Scripts\python.exe"
Write-Host "Instalando dependencias Python..."
& $Python -m pip install -r requirements.txt

if (-not (Test-Path ".env")) {
    Write-Host "Criando .env a partir de .env.example..."
    Copy-Item ".env.example" ".env"
    Write-Host "Edite o arquivo .env e preencha POSTGRES_PASSWORD antes de rodar o pipeline."
}

if (-not $SkipFrontend) {
    Write-Host "Instalando dependencias do frontend..."
    Push-Location "frontend"
    npm.cmd install
    Pop-Location
}

Write-Host "Setup concluido."
