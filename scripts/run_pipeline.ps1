param(
    [int]$Rows = 1000,
    [float]$MinSupport = 0.1,
    [int]$MaxMiningRows = 500,
    [switch]$SkipLoad,
    [switch]$SkipPublicHealth
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Ambiente virtual nao encontrado. Execute scripts\setup.ps1 primeiro."
}

if (-not (Test-Path ".env")) {
    throw "Arquivo .env nao encontrado. Execute scripts\setup.ps1 e preencha as credenciais."
}

Write-Host "1/8 Analisando schema..."
& $Python main.py analyze-schema

if (-not $SkipPublicHealth) {
    Write-Host "2/8 Preparando ETL publico..."
    & $Python main.py extract-public-health
    & $Python main.py transform-public-health
    & $Python main.py load-public-health
}

Write-Host "3/8 Criando perfis e modelo gerador..."
& $Python main.py profile-data
& $Python main.py train-generator

Write-Host "4/8 Gerando dados sinteticos..."
& $Python main.py generate-synthetic --rows $Rows --trained

if (-not $SkipLoad) {
    Write-Host "5/8 Carregando schema sintetico..."
    & $Python main.py load-synthetic --replace-synthetic
}

Write-Host "6/8 Validando dados..."
& $Python main.py validate

Write-Host "7/8 Minerando padroes..."
& $Python main.py mine-patterns --min-support $MinSupport --max-mining-rows $MaxMiningRows

Write-Host "8/8 Exportando analytics..."
& $Python main.py export-analytics

Write-Host "Gerando relatorio final..."
& $Python main.py report

Write-Host "Pipeline concluido."
Write-Host "Para abrir o painel, execute: scripts\start_dashboard.ps1"
