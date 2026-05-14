from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config.settings import Settings
from src.database.connection import quote_identifier
from src.parser.selector import should_include_table
from src.utils.io import read_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


TYPE_MAP = {
    "integer": "integer",
    "bigint": "bigint",
    "smallint": "smallint",
    "boolean": "boolean",
    "date": "date",
    "timestamp without time zone": "timestamp",
    "timestamp with time zone": "timestamptz",
    "numeric": "numeric",
    "double precision": "double precision",
    "real": "real",
    "text": "text",
    "character varying": "varchar",
    "character": "char",
}


def _sql_type(column: dict) -> str:
    data_type = (column.get("data_type") or "text").lower()
    sql_type = TYPE_MAP.get(data_type, "text")
    if sql_type in {"varchar", "char"} and column.get("character_maximum_length"):
        return f"{sql_type}({int(column['character_maximum_length'])})"
    if sql_type == "numeric" and column.get("numeric_precision"):
        precision = int(column["numeric_precision"])
        scale = int(column.get("numeric_scale") or 0)
        return f"numeric({precision},{scale})"
    return sql_type


def _create_table_sql(schema: str, table: dict) -> str:
    column_defs = []
    for column in table.get("columns", []):
        nullable = "" if column.get("is_nullable") == "YES" else " not null"
        column_defs.append(
            f"{quote_identifier(column['column_name'])} {_sql_type(column)}{nullable}"
        )
    if table.get("primary_key"):
        pk_cols = ", ".join(quote_identifier(col) for col in table["primary_key"])
        column_defs.append(f"primary key ({pk_cols})")
    body = ",\n  ".join(column_defs)
    return (
        f"create table if not exists {quote_identifier(schema)}."
        f"{quote_identifier(table['table_name'])} (\n  {body}\n)"
    )


def _create_foreign_key_sql(schema: str, table: dict, fk: dict) -> str:
    constraint = f"fk_{table['table_name']}_{fk['column_name']}"
    return (
        f"alter table {quote_identifier(schema)}.{quote_identifier(table['table_name'])} "
        f"add constraint {quote_identifier(constraint)} foreign key "
        f"({quote_identifier(fk['column_name'])}) references "
        f"{quote_identifier(schema)}.{quote_identifier(fk['foreign_table_name'])}"
        f"({quote_identifier(fk['foreign_column_name'])})"
    )


def _existing_constraints(engine: Engine, schema: str) -> set[str]:
    sql = """
        select constraint_name
        from information_schema.table_constraints
        where table_schema = :schema
    """
    with engine.connect() as conn:
        rows = conn.execute(text(sql), {"schema": schema}).scalars().all()
    return set(rows)


def _guard_schemas(settings: Settings) -> None:
    if settings.source_schema == settings.synthetic_schema:
        raise ValueError("Schema sintetico nao pode ser igual ao schema real de origem.")
    if settings.synthetic_schema.lower() in {"public", "pg_catalog", "information_schema"}:
        raise ValueError("Schema sintetico invalido ou reservado.")


def load_synthetic_data(
    engine: Engine,
    metadata_path: Path,
    synthetic_dir: Path,
    settings: Settings,
    replace: bool = False,
    include: Iterable[str] | None = None,
    exclude: Iterable[str] | None = None,
) -> None:
    _guard_schemas(settings)
    metadata = read_json(metadata_path)
    include_list = list(include) if include else None
    exclude_list = list(exclude) if exclude else None
    tables = [
        table
        for table in metadata["tables"]
        if should_include_table(table, include_list, exclude_list)
    ]

    with engine.begin() as conn:
        conn.execute(text(f"create schema if not exists {quote_identifier(settings.synthetic_schema)}"))
        if replace:
            for table in reversed(tables):
                conn.execute(
                    text(
                        f"drop table if exists {quote_identifier(settings.synthetic_schema)}."
                        f"{quote_identifier(table['table_name'])} cascade"
                    )
                )
        for table in tables:
            conn.execute(text(_create_table_sql(settings.synthetic_schema, table)))

    for table in tables:
        csv_path = synthetic_dir / f"{table['table_name']}.csv"
        if not csv_path.exists():
            LOGGER.warning("CSV sintetico ausente, pulando tabela %s", table["table_name"])
            continue
        frame = pd.read_csv(csv_path)
        frame.to_sql(
            table["table_name"],
            engine,
            schema=settings.synthetic_schema,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=1000,
        )
        LOGGER.info("Tabela carregada no schema sintetico: %s", table["table_name"])

    existing = _existing_constraints(engine, settings.synthetic_schema)
    for table in tables:
        for fk in table.get("foreign_keys", []):
            name = f"fk_{table['table_name']}_{fk['column_name']}"
            if name in existing:
                continue
            try:
                with engine.begin() as conn:
                    conn.execute(text(_create_foreign_key_sql(settings.synthetic_schema, table, fk)))
            except Exception as exc:  # noqa: BLE001
                LOGGER.warning("FK sintetica nao criada (%s): %s", name, exc)
