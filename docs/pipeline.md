# Pipeline

## Etapas

1. `analyze-schema`: le schemas, tabelas, colunas, chaves, constraints e contagens.
2. `extract-public-health`: prepara camada de coleta de dados publicos de saude.
3. `transform-public-health`: padroniza datasets publicos agregados.
4. `load-public-health`: prepara carga de dados publicos agregados.
5. `generate-synthetic`: gera CSVs sinteticos a partir dos metadados.
6. `load-synthetic`: cria o schema sintetico e carrega os CSVs.
7. `validate`: compara dados reais e sinteticos por agregados seguros.
8. `mine-patterns`: aplica Apriori e FP-Growth nos dados sinteticos.
9. `export-analytics`: gera JSON, CSV, PNG e relatorios analiticos.
10. `start-api`: inicia a API FastAPI local.
11. `start-dashboard`: inicia o frontend React local.
12. `run-all`: executa o fluxo de processamento.

## Saidas

- `docs/schema_analysis/schema_metadata.json`
- `docs/schema_analysis/selected_tables.json`
- `output/synthetic/*.csv`
- `output/validation/*`
- `output/mining/*`
- `output/analytics/*`
- `output/dashboards/*`
- `output/reports/*`

## API Local

Execute:

```bash
python main.py start-api
```

Endpoints:

```text
GET /analytics/summary
GET /analytics/age-distribution
GET /analytics/gender-distribution
GET /analytics/procedures
GET /analytics/diagnostics
GET /analytics/association-rules
GET /analytics/synthetic-vs-public
```

## Dashboard Local

Execute a API e depois o frontend:

```bash
python main.py start-api
python main.py start-dashboard
```

O painel consome somente dados sinteticos, metadados e agregados seguros.
