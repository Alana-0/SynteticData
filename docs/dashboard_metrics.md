# Metricas dos Dashboards Analiticos

Os dashboards locais usam apenas dados sinteticos, metadados e dados publicos agregados.
Nenhum dado real sensivel e exibido.

## Formulas

Incidencia absoluta:

```text
quantidade de ocorrencias de um evento
```

Incidencia percentual:

```text
(quantidade do evento / total de eventos) * 100
```

Taxa por 1.000 registros:

```text
(quantidade do evento / total da populacao analisada) * 1000
```

Diferenca percentual entre sintetico e publico:

```text
((valor_sintetico - valor_publico) / valor_publico) * 100
```

## Endpoints

```text
GET /analytics/summary
GET /analytics/incidence/diagnostics
GET /analytics/incidence/procedures
GET /analytics/incidence/demographics
GET /analytics/incidence/temporal
GET /analytics/incidence/geographic
GET /analytics/synthetic-vs-public
GET /analytics/data-quality
GET /analytics/association-rules
```

## Filtros

Os endpoints aceitam filtros quando aplicavel:

```text
uf
municipality
category
page
page_size
```

## Privacidade

- Dados reais do banco hospitalar sao usados somente em agregados seguros.
- Campos identificaveis nao sao exibidos.
- Dados publicos sao territoriais/agregados.
- Dados sinteticos podem ser visualizados sem conter individuos reais.
