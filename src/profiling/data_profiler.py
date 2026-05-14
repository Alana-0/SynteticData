from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config.settings import Settings
from src.database.connection import quote_identifier
from src.utils.io import ensure_dir, read_json, write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


NUMERIC_TYPES = ("integer", "bigint", "smallint", "numeric", "decimal", "double precision", "real")
DATE_TYPES = ("date", "timestamp", "timestamp without time zone", "timestamp with time zone")
JSON_TYPES = ("json", "jsonb")


def _scalar(engine: Engine, sql: str) -> object:
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar()


def _numeric_profile(engine: Engine, schema: str, table: str, column: str) -> dict:
    col = quote_identifier(column)
    sql = f"""
        select
            count(*) as total,
            count({col}) as non_null,
            avg({col}::numeric) as mean,
            stddev({col}::numeric) as stddev,
            min({col}::numeric) as min,
            max({col}::numeric) as max
        from {quote_identifier(schema)}.{quote_identifier(table)}
    """
    with engine.connect() as conn:
        row = dict(conn.execute(text(sql)).mappings().one())
    total = int(row.get("total") or 0)
    non_null = int(row.get("non_null") or 0)
    return {
        "kind": "numeric",
        "total": total,
        "null_rate": 1 - (non_null / total) if total else 0,
        "mean": float(row["mean"]) if row.get("mean") is not None else None,
        "stddev": float(row["stddev"]) if row.get("stddev") is not None else None,
        "min": float(row["min"]) if row.get("min") is not None else None,
        "max": float(row["max"]) if row.get("max") is not None else None,
    }


def _date_profile(engine: Engine, schema: str, table: str, column: str) -> dict:
    col = quote_identifier(column)
    sql = f"""
        select count(*) as total, count({col}) as non_null, min({col}) as min, max({col}) as max
        from {quote_identifier(schema)}.{quote_identifier(table)}
    """
    with engine.connect() as conn:
        row = dict(conn.execute(text(sql)).mappings().one())
    total = int(row.get("total") or 0)
    non_null = int(row.get("non_null") or 0)
    return {
        "kind": "date",
        "total": total,
        "null_rate": 1 - (non_null / total) if total else 0,
        "min": str(row["min"]) if row.get("min") is not None else None,
        "max": str(row["max"]) if row.get("max") is not None else None,
    }


def _categorical_profile(engine: Engine, schema: str, table: str, column: str, safe_values: bool) -> dict:
    col = quote_identifier(column)
    table_ref = f"{quote_identifier(schema)}.{quote_identifier(table)}"
    total = int(_scalar(engine, f"select count(*) from {table_ref}") or 0)
    non_null = int(_scalar(engine, f"select count({col}) from {table_ref}") or 0)
    distinct_count = int(_scalar(engine, f"select count(distinct {col}) from {table_ref}") or 0)
    categories = []
    if safe_values and 0 < distinct_count <= 50:
        sql = f"""
            select {col}::text as value, count(*) as total
            from {table_ref}
            where {col} is not null
            group by {col}
            order by total desc
            limit 20
        """
        with engine.connect() as conn:
            rows = conn.execute(text(sql)).mappings().all()
        denom = sum(int(row["total"]) for row in rows) or 1
        categories = [
            {"value": str(row["value"]), "probability": int(row["total"]) / denom}
            for row in rows
        ]
    elif distinct_count:
        top = min(distinct_count, 20)
        categories = [{"value": f"category_{idx:03d}", "probability": 1 / top} for idx in range(1, top + 1)]
    return {
        "kind": "categorical",
        "total": total,
        "null_rate": 1 - (non_null / total) if total else 0,
        "distinct_count": distinct_count,
        "categories": categories,
        "values_masked": not safe_values,
    }


def _json_profile(engine: Engine, schema: str, table: str, column: str) -> dict:
    col = quote_identifier(column)
    table_ref = f"{quote_identifier(schema)}.{quote_identifier(table)}"
    sql = f"select count(*) as total, count({col}) as non_null from {table_ref}"
    with engine.connect() as conn:
        row = dict(conn.execute(text(sql)).mappings().one())
    total = int(row.get("total") or 0)
    non_null = int(row.get("non_null") or 0)
    return {
        "kind": "json",
        "total": total,
        "null_rate": 1 - (non_null / total) if total else 0,
        "distinct_count": None,
        "categories": [],
        "values_masked": True,
    }


def profile_data(
    engine: Engine,
    settings: Settings,
    metadata_path: Path = Path("docs/schema_analysis/schema_metadata.json"),
    output_dir: Path = Path("training/profiles"),
    max_tables: int | None = None,
) -> dict:
    metadata = read_json(metadata_path)
    ensure_dir(output_dir)
    profiles = {}
    rows = []
    tables = metadata.get("tables", [])[:max_tables]
    for table in tables:
        table_name = table["table_name"]
        for column in table.get("columns", []):
            column_name = column["column_name"]
            key = f"{table_name}.{column_name}"
            data_type = (column.get("data_type") or "").lower()
            safe_values = not column.get("is_possible_identifier", False)
            try:
                if data_type in JSON_TYPES:
                    profile = _json_profile(engine, settings.source_schema, table_name, column_name)
                elif data_type in NUMERIC_TYPES:
                    profile = _numeric_profile(engine, settings.source_schema, table_name, column_name)
                elif any(token in data_type for token in DATE_TYPES):
                    profile = _date_profile(engine, settings.source_schema, table_name, column_name)
                else:
                    profile = _categorical_profile(engine, settings.source_schema, table_name, column_name, safe_values)
            except Exception as exc:  # noqa: BLE001
                LOGGER.warning("Perfil indisponivel para %s: %s", key, exc)
                continue
            profile.update({"table_name": table_name, "column_name": column_name, "data_type": data_type})
            profiles[key] = profile
            rows.append(
                {
                    "table_name": table_name,
                    "column_name": column_name,
                    "kind": profile["kind"],
                    "total": profile.get("total"),
                    "null_rate": profile.get("null_rate"),
                    "distinct_count": profile.get("distinct_count"),
                }
            )
    payload = {"source_schema": settings.source_schema, "columns": profiles}
    write_json(output_dir / "column_profiles.json", payload)
    pd.DataFrame(rows).to_csv(output_dir / "column_profiles_summary.csv", index=False)
    LOGGER.info("Perfis estatisticos salvos em %s", output_dir)
    return payload
