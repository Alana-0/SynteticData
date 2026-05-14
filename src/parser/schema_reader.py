from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config.settings import Settings
from src.database.connection import quote_identifier
from src.parser.selector import infer_field_role, should_include_table, table_relevance_score
from src.utils.io import write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


def _fetch_all(engine: Engine, sql: str, params: dict | None = None) -> list[dict]:
    with engine.connect() as conn:
        rows = conn.execute(text(sql), params or {}).mappings().all()
    return [dict(row) for row in rows]


def list_schemas(engine: Engine) -> list[str]:
    sql = """
        select schema_name
        from information_schema.schemata
        where schema_name not like 'pg_%'
        order by schema_name
    """
    return [row["schema_name"] for row in _fetch_all(engine, sql)]


def list_tables(engine: Engine, schema: str) -> list[dict]:
    sql = """
        select table_schema, table_name, table_type
        from information_schema.tables
        where table_schema = :schema
          and table_type = 'BASE TABLE'
        order by table_name
    """
    return _fetch_all(engine, sql, {"schema": schema})


def list_columns(engine: Engine, schema: str) -> list[dict]:
    sql = """
        select
            table_schema,
            table_name,
            column_name,
            ordinal_position,
            column_default,
            is_nullable,
            data_type,
            udt_name,
            character_maximum_length,
            numeric_precision,
            numeric_scale,
            datetime_precision
        from information_schema.columns
        where table_schema = :schema
        order by table_name, ordinal_position
    """
    return _fetch_all(engine, sql, {"schema": schema})


def list_constraints(engine: Engine, schema: str) -> dict:
    pk_sql = """
        select
            kcu.table_name,
            kcu.column_name,
            kcu.constraint_name
        from information_schema.table_constraints tc
        join information_schema.key_column_usage kcu
          on tc.constraint_name = kcu.constraint_name
         and tc.table_schema = kcu.table_schema
        where tc.table_schema = :schema
          and tc.constraint_type = 'PRIMARY KEY'
        order by kcu.table_name, kcu.ordinal_position
    """
    fk_sql = """
        select
            kcu.table_name,
            kcu.column_name,
            ccu.table_schema as foreign_table_schema,
            ccu.table_name as foreign_table_name,
            ccu.column_name as foreign_column_name,
            kcu.constraint_name
        from information_schema.table_constraints tc
        join information_schema.key_column_usage kcu
          on tc.constraint_name = kcu.constraint_name
         and tc.table_schema = kcu.table_schema
        join information_schema.constraint_column_usage ccu
          on ccu.constraint_name = tc.constraint_name
         and ccu.table_schema = tc.table_schema
        where tc.table_schema = :schema
          and tc.constraint_type = 'FOREIGN KEY'
        order by kcu.table_name, kcu.ordinal_position
    """
    check_sql = """
        select tc.table_name, tc.constraint_name, cc.check_clause
        from information_schema.table_constraints tc
        join information_schema.check_constraints cc
          on tc.constraint_name = cc.constraint_name
         and tc.constraint_schema = cc.constraint_schema
        where tc.table_schema = :schema
          and tc.constraint_type = 'CHECK'
        order by tc.table_name, tc.constraint_name
    """
    return {
        "primary_keys": _fetch_all(engine, pk_sql, {"schema": schema}),
        "foreign_keys": _fetch_all(engine, fk_sql, {"schema": schema}),
        "checks": _fetch_all(engine, check_sql, {"schema": schema}),
    }


def _safe_row_count(engine: Engine, schema: str, table_name: str) -> int:
    sql = f"select count(*) as total from {quote_identifier(schema)}.{quote_identifier(table_name)}"
    with engine.connect() as conn:
        return int(conn.execute(text(sql)).scalar_one())


def _attach_metadata(
    tables: list[dict],
    columns: list[dict],
    constraints: dict,
    row_counts: dict[str, int],
) -> list[dict]:
    pk_map: dict[str, list[str]] = {}
    for pk in constraints["primary_keys"]:
        pk_map.setdefault(pk["table_name"], []).append(pk["column_name"])

    fk_map: dict[str, list[dict]] = {}
    for fk in constraints["foreign_keys"]:
        fk_map.setdefault(fk["table_name"], []).append(fk)

    check_map: dict[str, list[dict]] = {}
    for check in constraints["checks"]:
        check_map.setdefault(check["table_name"], []).append(check)

    column_map: dict[str, list[dict]] = {}
    for column in columns:
        role = infer_field_role(column["column_name"], column.get("data_type", ""))
        enriched = {
            **column,
            "semantic_role": role.role,
            "is_possible_identifier": role.is_identifier,
            "is_analytical_candidate": role.is_relevant,
        }
        column_map.setdefault(column["table_name"], []).append(enriched)

    enriched_tables = []
    for table in tables:
        table_name = table["table_name"]
        enriched = {
            **table,
            "row_count": row_counts.get(table_name, 0),
            "columns": column_map.get(table_name, []),
            "primary_key": pk_map.get(table_name, []),
            "foreign_keys": fk_map.get(table_name, []),
            "checks": check_map.get(table_name, []),
        }
        enriched["relevance_score"] = table_relevance_score(enriched)
        enriched_tables.append(enriched)
    return sorted(enriched_tables, key=lambda item: item["relevance_score"], reverse=True)


def analyze_schema(
    engine: Engine,
    settings: Settings,
    include: Iterable[str] | None = None,
    exclude: Iterable[str] | None = None,
) -> dict:
    source_schema = settings.source_schema
    LOGGER.info("Analisando schema de origem '%s' em modo somente leitura.", source_schema)

    schemas = list_schemas(engine)
    if source_schema not in schemas:
        raise ValueError(f"Schema de origem nao encontrado: {source_schema}")

    include_list = list(include) if include else None
    exclude_list = list(exclude) if exclude else None
    tables = [
        table
        for table in list_tables(engine, source_schema)
        if should_include_table(table, include_list, exclude_list)
    ]
    columns = [
        column
        for column in list_columns(engine, source_schema)
        if any(column["table_name"] == table["table_name"] for table in tables)
    ]
    constraints = list_constraints(engine, source_schema)

    row_counts = {}
    for table in tables:
        row_counts[table["table_name"]] = _safe_row_count(engine, source_schema, table["table_name"])

    enriched_tables = _attach_metadata(tables, columns, constraints, row_counts)
    metadata = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "database": settings.postgres_db,
        "source_schema": source_schema,
        "synthetic_schema": settings.synthetic_schema,
        "schemas": schemas,
        "tables": enriched_tables,
    }

    output_dir = Path("docs/schema_analysis")
    write_json(output_dir / "schema_metadata.json", metadata)
    write_json(
        output_dir / "selected_tables.json",
        {
            "selection_strategy": "Ordenacao por relevancia sem persistir amostras reais.",
            "tables": [
                {
                    "table_name": table["table_name"],
                    "row_count": table["row_count"],
                    "relevance_score": table["relevance_score"],
                    "analytical_columns": [
                        column["column_name"]
                        for column in table["columns"]
                        if column["is_analytical_candidate"]
                    ],
                }
                for table in enriched_tables
                if table["relevance_score"] > 0
            ],
        },
    )

    pd.DataFrame(
        [
            {
                "table_name": table["table_name"],
                "row_count": table["row_count"],
                "columns": len(table["columns"]),
                "primary_key_columns": len(table["primary_key"]),
                "foreign_keys": len(table["foreign_keys"]),
                "relevance_score": table["relevance_score"],
            }
            for table in enriched_tables
        ]
    ).to_csv(output_dir / "table_summary.csv", index=False)

    LOGGER.info("Analise salva em %s", output_dir)
    return metadata
