from __future__ import annotations

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.services.analytics_service import AnalyticsService


app = FastAPI(
    title="API Analitica Local - Dados Sinteticos Hospitalares",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

service = AnalyticsService()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/analytics/summary")
def summary() -> dict:
    return service.summary()


@app.get("/analytics/incidence/diagnostics")
def incidence_diagnostics(category: str | None = None) -> list[dict]:
    return service.incidence_diagnostics(category=category)


@app.get("/analytics/incidence/procedures")
def incidence_procedures(category: str | None = None) -> list[dict]:
    return service.incidence_procedures(category=category)


@app.get("/analytics/incidence/demographics")
def incidence_demographics() -> dict:
    return service.incidence_demographics()


@app.get("/analytics/incidence/temporal")
def incidence_temporal() -> list[dict]:
    return service.incidence_temporal()


@app.get("/analytics/incidence/geographic")
def incidence_geographic(uf: str | None = None, municipality: str | None = None) -> list[dict]:
    return service.incidence_geographic(uf=uf, municipality=municipality)


@app.get("/analytics/age-distribution")
def age_distribution() -> list[dict]:
    return service.age_distribution()


@app.get("/analytics/gender-distribution")
def gender_distribution() -> list[dict]:
    return service.gender_distribution()


@app.get("/analytics/procedures")
def procedures(category: str | None = None) -> list[dict]:
    return service.procedures(category=category)


@app.get("/analytics/diagnostics")
def diagnostics(category: str | None = None) -> list[dict]:
    return service.diagnostics(category=category)


@app.get("/analytics/geography")
def geography(uf: str | None = None, municipality: str | None = None) -> list[dict]:
    return service.geography(uf=uf, municipality=municipality)


@app.get("/analytics/public-municipalities")
def public_municipalities(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=500),
) -> dict:
    return service.public_municipalities(page=page, page_size=page_size)


@app.get("/analytics/temporal-evolution")
def temporal_evolution() -> list[dict]:
    return service.temporal_evolution()


@app.get("/analytics/association-rules")
def association_rules(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
) -> dict:
    return service.association_rules(page=page, page_size=page_size)


@app.get("/analytics/synthetic-vs-public")
def synthetic_vs_public(limit: int = Query(default=100, ge=1, le=1000)) -> list[dict]:
    return service.synthetic_vs_public(limit=limit)


@app.get("/analytics/quality")
def quality(limit: int = Query(default=200, ge=1, le=1000)) -> list[dict]:
    return service.quality_metrics(limit=limit)


@app.get("/analytics/quality-summary")
def quality_summary() -> dict:
    return service.quality_summary()


@app.get("/analytics/data-quality")
def data_quality() -> dict:
    return service.data_quality()


@app.get("/analytics/integrity")
def integrity() -> dict:
    return service.integrity()


@app.get("/analytics/tables")
def analytical_tables(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
) -> dict:
    return service.analytical_tables(page=page, page_size=page_size)


@app.get("/analytics/table-relevance")
def table_relevance(limit: int = Query(default=30, ge=1, le=200)) -> list[dict]:
    return service.table_relevance(limit=limit)
