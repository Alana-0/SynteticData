# Arquitetura Big Data para Dados Sinteticos Hospitalares

Projeto academico para simular, armazenar, validar, minerar padroes e visualizar dados sinteticos hospitalares em dashboards analiticos locais, respeitando a LGPD e evitando exposicao de dados reais sensiveis.

## Objetivo

Criar uma base sintetica hospitalar compativel com a arquitetura real do PostgreSQL `esus`, permitindo pesquisas, testes, mineracao de padroes, validacao estatistica e dashboards interativos sem usar dados identificaveis.

## Seguranca e LGPD

- A conexao permitida e somente com `jdbc:postgresql://localhost:5433/esus`.
- Credenciais ficam em `.env`, nunca no codigo.
- O pipeline nao exporta amostras reais.
- O schema real e apenas lido para metadados e agregados.
- Dados sinteticos sao criados no schema separado `synthetic_hospital`.
- Dashboards exibem apenas dados sinteticos ou agregados seguros.
- O sistema bloqueia destino igual ao schema real.

## Estrutura

```text
src/
  config/         configuracoes e variaveis de ambiente
  database/       conexao e utilitarios PostgreSQL
  parser/         introspeccao do schema e selecao de campos
  public_health/  ETL publico preparado para expansao
  synthetic/      geracao e carga dos dados sinteticos
  validation/     validacao estatistica agregada
  mining/         Apriori, FP-Growth e regras de associacao
  dashboards/     exportacoes analiticas e runner do frontend
backend/
  api/            endpoints REST locais
  services/       regras analiticas
  analytics/      espaco para consultas analiticas futuras
  repositories/   leitura de artefatos seguros
frontend/
  src/
    app/
    components/
    charts/
    dashboards/
    hooks/
    services/
    types/
docs/
output/
  analytics/
  dashboards/
  reports/
```

## Instalacao

### Modo facil no Windows

No terminal do VS Code:

```powershell
scripts\setup.bat
```

Depois edite o `.env` e preencha `POSTGRES_PASSWORD`.

Para rodar o pipeline completo:

```powershell
scripts\run_all.bat
```

Para abrir o sistema local, use dois terminais:

```powershell
scripts\start_api.bat
```

```powershell
scripts\start_dashboard.bat
```

Abra:

```text
http://localhost:5173
```

Atalhos PowerShell equivalentes:

```powershell
.\scripts\setup.ps1
.\scripts\run_pipeline.ps1
.\scripts\start_api.ps1
.\scripts\start_dashboard.ps1
```

### Modo manual

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Preencha o `.env` localmente:

```env
POSTGRES_HOST=localhost
POSTGRES_PORT=5433
POSTGRES_DB=esus
POSTGRES_USER=postgres
POSTGRES_PASSWORD=sua_senha_local
SOURCE_SCHEMA=public
SYNTHETIC_SCHEMA=synthetic_hospital
```

Instale o frontend:

```bash
cd frontend
npm.cmd install
cd ..
```

## Scripts Principais

```bash
python main.py analyze-schema
python main.py extract-public-health
python main.py transform-public-health
python main.py load-public-health
python main.py profile-data
python main.py train-generator
python main.py generate-synthetic
python main.py load-synthetic --replace-synthetic
python main.py validate
python main.py mine-patterns
python main.py export-analytics
python main.py report
python main.py doctor
python main.py start-api
python main.py start-dashboard
python main.py run-all --replace-synthetic
```

`load-postgres` continua disponivel como alias de compatibilidade para `load-synthetic`.

## API Analitica Local

Execute:

```bash
python main.py start-api
```

Endpoints principais:

```text
GET /analytics/summary
GET /analytics/incidence/diagnostics
GET /analytics/incidence/procedures
GET /analytics/incidence/demographics
GET /analytics/incidence/temporal
GET /analytics/incidence/geographic
GET /analytics/age-distribution
GET /analytics/gender-distribution
GET /analytics/procedures
GET /analytics/diagnostics
GET /analytics/geography
GET /analytics/public-municipalities
GET /analytics/temporal-evolution
GET /analytics/association-rules
GET /analytics/synthetic-vs-public
GET /analytics/quality
GET /analytics/data-quality
GET /analytics/integrity
GET /analytics/tables
```

## Dashboards Analiticos Locais

O projeto nao depende de Power BI. O frontend local em React, TypeScript, TailwindCSS e Recharts consome a API FastAPI.

Em um terminal:

```bash
python main.py start-api
```

Em outro terminal:

```bash
python main.py start-dashboard
```

Acesse:

```text
http://localhost:5173
```

Os dashboards incluem distribuicao de idade, sexo, evolucao temporal, procedimentos, diagnosticos, comparacao entre dados publicos/agregados e sinteticos, qualidade estatistica, integridade e regras de associacao.
Tambem ha filtros por UF, municipio e categoria clinica.

A camada publica inicial usa a API oficial de Localidades do IBGE para coletar UFs e municipios:

```text
https://servicodados.ibge.gov.br/api/v1/localidades/estados
https://servicodados.ibge.gov.br/api/v1/localidades/municipios
```

## Exportacoes Analiticas

Em vez de exportar para Power BI, o projeto gera:

- JSON analiticos;
- CSV analiticos;
- snapshots de metricas;
- graficos PNG;
- datasets prontos para dashboards locais.

Saidas:

```text
output/analytics/
output/dashboards/
output/reports/
```

## Fluxo Final

1. Conectar ao PostgreSQL `esus`.
2. Inspecionar estrutura do SUS PEC/e-SUS.
3. Coletar dados publicos de saude.
4. Transformar e padronizar dados.
5. Perfil estatistico seguro e treinamento do modelo gerador.
6. Gerar dados sinteticos, opcionalmente com `--trained`.
7. Validar qualidade estatistica.
8. Minerar padroes.
9. Disponibilizar APIs analiticas locais.
10. Exibir dashboards analiticos interativos localmente.
11. Exportar relatorios e metricas.

## Evolucao Big Data

A arquitetura esta preparada para crescer para data lake com HDFS ou MinIO, processamento distribuido com Spark/Dask, orquestracao com Airflow/Prefect, APIs analiticas escalaveis e dashboards distribuidos.
