from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import requests
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config.settings import Settings
from src.database.connection import quote_identifier
from src.utils.io import ensure_dir, write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)

IBGE_BASE_URL = "https://servicodados.ibge.gov.br/api/v1/localidades"
MUNICIPALITIES_URL = f"{IBGE_BASE_URL}/municipios"
STATES_URL = f"{IBGE_BASE_URL}/estados"


def _fetch_json(url: str) -> list[dict[str, Any]]:
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise ValueError(f"Resposta inesperada da API publica: {url}")
    return payload


def _write_raw_json(path: Path, payload: list[dict[str, Any]]) -> None:
    write_json(path, payload)


def _load_raw_json(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    import json

    with path.open("r", encoding="utf-8") as file:
        payload = json.load(file)
    return payload if isinstance(payload, list) else []


def extract_public_health(output_dir: Path = Path("output/public_health/raw")) -> dict:
    """Coleta dados publicos territoriais do IBGE.

    Fonte oficial: API de Localidades do IBGE. Os dados sao publicos e nao
    contem informacoes pessoais ou sensiveis.
    """

    ensure_dir(output_dir)
    states = _fetch_json(STATES_URL)
    municipalities = _fetch_json(MUNICIPALITIES_URL)

    _write_raw_json(output_dir / "ibge_states.json", states)
    _write_raw_json(output_dir / "ibge_municipalities.json", municipalities)

    manifest = {
        "status": "extracted",
        "source": "IBGE API de Localidades",
        "states_url": STATES_URL,
        "municipalities_url": MUNICIPALITIES_URL,
        "states": len(states),
        "municipalities": len(municipalities),
        "privacy_note": "Dados publicos territoriais, sem dados pessoais.",
    }
    write_json(output_dir / "manifest.json", manifest)
    LOGGER.info("Dados publicos IBGE coletados: %s UFs, %s municipios.", len(states), len(municipalities))
    return manifest


def _state_row(item: dict[str, Any]) -> dict[str, Any]:
    region = item.get("regiao") or {}
    return {
        "uf_id": item.get("id"),
        "uf_sigla": item.get("sigla"),
        "uf_nome": item.get("nome"),
        "regiao_id": region.get("id"),
        "regiao_sigla": region.get("sigla"),
        "regiao_nome": region.get("nome"),
    }


def _municipality_row(item: dict[str, Any]) -> dict[str, Any]:
    micro = item.get("microrregiao") or {}
    meso = micro.get("mesorregiao") or {}
    uf = meso.get("UF") or {}
    region = uf.get("regiao") or {}
    immediate = item.get("regiao-imediata") or {}
    intermediate = immediate.get("regiao-intermediaria") or {}
    return {
        "municipio_id": item.get("id"),
        "municipio_nome": item.get("nome"),
        "uf_id": uf.get("id"),
        "uf_sigla": uf.get("sigla"),
        "uf_nome": uf.get("nome"),
        "regiao_id": region.get("id"),
        "regiao_sigla": region.get("sigla"),
        "regiao_nome": region.get("nome"),
        "mesorregiao_id": meso.get("id"),
        "mesorregiao_nome": meso.get("nome"),
        "microrregiao_id": micro.get("id"),
        "microrregiao_nome": micro.get("nome"),
        "regiao_imediata_id": immediate.get("id"),
        "regiao_imediata_nome": immediate.get("nome"),
        "regiao_intermediaria_id": intermediate.get("id"),
        "regiao_intermediaria_nome": intermediate.get("nome"),
    }


def transform_public_health(
    raw_dir: Path = Path("output/public_health/raw"),
    output_dir: Path = Path("output/public_health/processed"),
) -> dict:
    ensure_dir(output_dir)
    states_payload = _load_raw_json(raw_dir / "ibge_states.json")
    municipalities_payload = _load_raw_json(raw_dir / "ibge_municipalities.json")
    if not states_payload or not municipalities_payload:
        raise FileNotFoundError(
            "Dados brutos do IBGE ausentes. Execute python main.py extract-public-health primeiro."
        )

    states = pd.DataFrame([_state_row(item) for item in states_payload])
    municipalities = pd.DataFrame([_municipality_row(item) for item in municipalities_payload])

    states = states.sort_values(["regiao_nome", "uf_sigla"]).reset_index(drop=True)
    municipalities = municipalities.sort_values(["uf_sigla", "municipio_nome"]).reset_index(drop=True)

    by_state = (
        municipalities.groupby(["regiao_nome", "uf_sigla", "uf_nome"], dropna=False)
        .size()
        .reset_index(name="valor_agregado")
    )
    by_state.insert(0, "indicador", "quantidade_municipios")
    by_state.insert(0, "periodo", "atual")

    by_region = (
        municipalities.groupby(["regiao_nome"], dropna=False)
        .size()
        .reset_index(name="valor_agregado")
    )
    by_region["uf_sigla"] = "BR"
    by_region["uf_nome"] = "Brasil"
    by_region.insert(0, "indicador", "quantidade_municipios_por_regiao")
    by_region.insert(0, "periodo", "atual")

    indicators = pd.concat([by_state, by_region], ignore_index=True)

    states.to_csv(output_dir / "ibge_states.csv", index=False)
    municipalities.to_csv(output_dir / "ibge_municipalities.csv", index=False)
    indicators.to_csv(output_dir / "public_health_indicators.csv", index=False)

    result = {
        "status": "transformed",
        "states": len(states),
        "municipalities": len(municipalities),
        "indicators": len(indicators),
        "outputs": [
            str(output_dir / "ibge_states.csv"),
            str(output_dir / "ibge_municipalities.csv"),
            str(output_dir / "public_health_indicators.csv"),
        ],
    }
    write_json(output_dir / "transform_report.json", result)
    LOGGER.info("Dados publicos transformados: %s municipios.", len(municipalities))
    return result


def _guard_public_schema(settings: Settings) -> None:
    blocked = {settings.source_schema, settings.synthetic_schema, "public", "pg_catalog", "information_schema"}
    if settings.public_health_schema in blocked:
        raise ValueError("Schema de dados publicos invalido ou conflita com schemas protegidos.")


def load_public_health(
    engine: Engine,
    settings: Settings,
    processed_dir: Path = Path("output/public_health/processed"),
    replace: bool = True,
) -> dict:
    _guard_public_schema(settings)
    files = {
        "ibge_states": processed_dir / "ibge_states.csv",
        "ibge_municipalities": processed_dir / "ibge_municipalities.csv",
        "public_health_indicators": processed_dir / "public_health_indicators.csv",
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(
            "Arquivos processados ausentes. Execute transform-public-health primeiro: "
            + ", ".join(missing)
        )

    schema = settings.public_health_schema
    with engine.begin() as conn:
        conn.execute(text(f"create schema if not exists {quote_identifier(schema)}"))
        if replace:
            for table in files:
                conn.execute(
                    text(
                        f"drop table if exists {quote_identifier(schema)}."
                        f"{quote_identifier(table)} cascade"
                    )
                )

    loaded = {}
    for table, path in files.items():
        frame = pd.read_csv(path)
        frame.to_sql(table, engine, schema=schema, if_exists="replace", index=False, method="multi")
        loaded[table] = len(frame)

    result = {
        "status": "loaded",
        "schema": schema,
        "tables": loaded,
        "privacy_note": "Carga contem apenas dados publicos agregados/territoriais do IBGE.",
    }
    write_json(Path("output/public_health/load_report.json"), result)
    LOGGER.info("Dados publicos carregados no schema %s.", schema)
    return result
