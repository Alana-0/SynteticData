# Pipeline

## Etapas

1. `analyze-schema`: le schemas, tabelas, colunas, chaves, constraints e contagens.
2. `extract-public-health`: coleta UFs e municipios da API publica de Localidades do IBGE.
3. `transform-public-health`: padroniza municipios, UFs e indicadores agregados.
4. `load-public-health`: carrega dados publicos no schema isolado `public_health`.
5. `profile-data`: gera perfis estatisticos agregados e seguros.
6. `train-generator`: cria modelo gerador sintetico a partir dos perfis.
7. `generate-synthetic --trained`: gera CSVs sinteticos usando o modelo quando disponivel.
8. `load-synthetic`: cria o schema sintetico e carrega os CSVs.
9. `validate`: compara dados reais e sinteticos por agregados seguros.
10. `mine-patterns`: aplica Apriori e FP-Growth nos dados sinteticos.
11. `export-analytics`: gera JSON, CSV, PNG e relatorios analiticos.
12. `start-api`: inicia a API FastAPI local.
13. `start-dashboard`: inicia o frontend React local.
14. `run-all`: executa o fluxo de processamento.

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
GET /analytics/geography
GET /analytics/public-municipalities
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
