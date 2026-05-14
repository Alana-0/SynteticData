param(
    [int]$ApiPort = 8000,
    [int]$DashboardPort = 5173
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Ambiente virtual nao encontrado. Execute scripts\setup.ps1 primeiro."
}

if (-not (Test-Path "frontend\node_modules")) {
    Write-Host "Dependencias do frontend nao encontradas. Instalando..."
    Push-Location "frontend"
    npm.cmd install
    Pop-Location
}

& $Python main.py start-dashboard --api-port $ApiPort --dashboard-port $DashboardPort
