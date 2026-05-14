# Arquitetura

## Visao Geral

O projeto separa ingestao, processamento, armazenamento, API analitica e visualizacao:

1. Ingestao: leitura de metadados e agregados do PostgreSQL real.
2. ETL publico: coleta de UFs e municipios pela API oficial de Localidades do IBGE.
3. Processamento: inferencia semantica, geracao sintetica, validacao e mineracao.
4. Armazenamento: schema separado `synthetic_hospital` e artefatos em `output/`.
5. API: FastAPI local com endpoints REST para metricas e consultas analiticas.
6. Frontend: React, TypeScript, TailwindCSS e Recharts para dashboards locais.

## Privacidade

- O banco real `esus` e acessado apenas via variaveis de ambiente.
- O pipeline nao grava amostras reais em arquivos.
- Campos potencialmente identificaveis sao marcados e recebem valores sinteticos.
- O schema de destino nunca pode ser igual ao schema de origem.
- A API e o frontend exibem somente dados sinteticos ou agregados.

## Backend/API

Estrutura:

```text
backend/
  api/
  services/
  analytics/
  repositories/
```

Responsabilidades:

- separar endpoints REST de regras analiticas;
- oferecer paginacao em endpoints tabulares;
- ler artefatos seguros do pipeline;
- preparar consultas otimizadas futuras diretamente no PostgreSQL sintetico ou em datasets publicos agregados.

## ETL Publico

A primeira fonte integrada e a API publica de Localidades do IBGE:

```text
https://servicodados.ibge.gov.br/api/v1/localidades/estados
https://servicodados.ibge.gov.br/api/v1/localidades/municipios
```

O ETL salva dados brutos em `output/public_health/raw/`, dados processados em
`output/public_health/processed/` e carrega tabelas no schema `public_health`.
Esses dados sao territoriais e publicos, sem informacoes pessoais.

## Frontend

Estrutura:

```text
frontend/
  src/
    app/
    components/
    charts/
    dashboards/
    hooks/
    services/
    types/
```

Dashboards previstos:

- distribuicao de idade;
- distribuicao de sexo;
- atendimentos por periodo;
- evolucao temporal;
- procedimentos e diagnosticos frequentes;
- distribuicao geografica;
- comparacao entre dados publicos e sinteticos;
- qualidade dos dados sinteticos;
- integridade referencial;
- regras de associacao;
- tabelas analiticas com paginacao.

## Evolucao Big Data

A estrutura atual pode evoluir para:

- HDFS ou MinIO como data lake;
- camadas bronze, silver e gold;
- processamento distribuido com Spark ou Dask;
- orquestracao com Airflow ou Prefect;
- API analitica escalavel;
- dashboards distribuidos e integrados a ambientes institucionais.
