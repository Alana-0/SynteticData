from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from faker import Faker

from src.config.settings import Settings
from src.parser.selector import infer_field_role, should_include_table
from src.utils.io import ensure_dir, read_json, write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


SEX_VALUES = ["F", "M", "I"]
DIAGNOSIS_VALUES = ["CID_A00", "CID_B20", "CID_E11", "CID_I10", "CID_J45", "CID_R51"]
PROCEDURE_VALUES = ["PROC_CONSULTA", "PROC_EXAME", "PROC_TRIAGEM", "PROC_MEDICACAO"]
CLASSIFICATION_VALUES = ["BAIXO", "MEDIO", "ALTO", "EMERGENCIA"]
UNIT_VALUES = ["UNIDADE_001", "UNIDADE_002", "UNIDADE_003", "UNIDADE_004"]


def _load_public_geo() -> dict[str, list]:
    path = Path("output/public_health/processed/ibge_municipalities.csv")
    if not path.exists():
        return {"municipality": [], "state": [], "ibge_code": []}
    frame = pd.read_csv(path)
    return {
        "municipality": frame.get("municipio_nome", pd.Series(dtype=str)).dropna().astype(str).tolist(),
        "state": frame.get("uf_sigla", pd.Series(dtype=str)).dropna().astype(str).tolist(),
        "ibge_code": frame.get("municipio_id", pd.Series(dtype=str)).dropna().astype(str).tolist(),
    }


def _is_integer_type(data_type: str, udt_name: str = "") -> bool:
    value = f"{data_type} {udt_name}".lower()
    return any(token in value for token in ("smallint", "integer", "bigint", "int2", "int4", "int8"))


def _is_float_type(data_type: str, udt_name: str = "") -> bool:
    value = f"{data_type} {udt_name}".lower()
    return any(token in value for token in ("numeric", "decimal", "double", "real", "float"))


def _is_date_type(data_type: str, udt_name: str = "") -> bool:
    value = f"{data_type} {udt_name}".lower()
    return "date" in value or "timestamp" in value


def _is_bool_type(data_type: str, udt_name: str = "") -> bool:
    return "bool" in f"{data_type} {udt_name}".lower()


def _nullable_mask(size: int, nullable: bool, rng: np.random.Generator) -> np.ndarray:
    if not nullable:
        return np.zeros(size, dtype=bool)
    return rng.random(size) < 0.08


def _apply_nulls(values: list, mask: np.ndarray) -> list:
    return [None if mask[index] else value for index, value in enumerate(values)]


def _date_values(size: int, rng: np.random.Generator, start_year: int = 2019) -> list[date]:
    start = date(start_year, 1, 1)
    span = (date.today() - start).days
    return [start + timedelta(days=int(day)) for day in rng.integers(0, max(span, 1), size=size)]


def _generate_column(
    column: dict,
    size: int,
    rng: np.random.Generator,
    fake: Faker,
    primary_keys: list[str],
    fk_values: dict[str, list],
    public_geo: dict[str, list],
    model_profile: dict | None = None,
) -> list:
    name = column["column_name"]
    data_type = column.get("data_type") or ""
    udt_name = column.get("udt_name") or ""
    nullable = column.get("is_nullable") == "YES"
    role = infer_field_role(name, data_type).role

    null_rate = None
    if model_profile:
        null_rate = model_profile.get("null_rate")

    if name in primary_keys:
        values = list(range(1, size + 1))
    elif name in fk_values and fk_values[name]:
        values = list(rng.choice(fk_values[name], size=size, replace=True))
    elif role == "sex":
        values = list(rng.choice(SEX_VALUES, size=size, p=[0.51, 0.48, 0.01]))
    elif role == "age":
        values = list(np.clip(rng.normal(42, 23, size=size).round(), 0, 105).astype(int))
    elif role == "birth_date":
        ages = np.clip(rng.normal(42, 23, size=size).round(), 0, 105).astype(int)
        values = [date.today() - timedelta(days=int(age * 365.25)) for age in ages]
    elif role == "blood_pressure":
        values = list(np.clip(rng.normal(125, 18, size=size).round(), 70, 220).astype(int))
    elif role == "diagnosis":
        values = list(rng.choice(DIAGNOSIS_VALUES, size=size))
    elif role == "procedure":
        values = list(rng.choice(PROCEDURE_VALUES, size=size))
    elif role == "exam":
        values = [f"EXAME_{int(code):03d}" for code in rng.integers(1, 30, size=size)]
    elif role == "unit":
        values = list(rng.choice(UNIT_VALUES, size=size))
    elif role == "municipality" and public_geo.get("municipality"):
        values = list(rng.choice(public_geo["municipality"], size=size))
    elif role == "state" and public_geo.get("state"):
        values = list(rng.choice(public_geo["state"], size=size))
    elif role == "ibge_code" and public_geo.get("ibge_code"):
        values = list(rng.choice(public_geo["ibge_code"], size=size))
    elif role == "classification":
        values = list(rng.choice(CLASSIFICATION_VALUES, size=size, p=[0.45, 0.32, 0.18, 0.05]))
    elif model_profile and model_profile.get("kind") == "categorical" and model_profile.get("categories"):
        categories = [item["value"] for item in model_profile["categories"]]
        probabilities = [item["probability"] for item in model_profile["categories"]]
        values = list(rng.choice(categories, size=size, p=probabilities))
    elif model_profile and model_profile.get("kind") == "numeric" and not _is_date_type(data_type, udt_name):
        mean = model_profile.get("mean") or 100
        stddev = model_profile.get("stddev") or 25
        min_value = model_profile.get("min")
        max_value = model_profile.get("max")
        values_array = rng.normal(float(mean), max(float(stddev), 1.0), size=size)
        if min_value is not None and max_value is not None:
            values_array = np.clip(values_array, float(min_value), float(max_value))
        values = list(np.round(values_array, 2 if _is_float_type(data_type, udt_name) else 0))
    elif role == "date" or _is_date_type(data_type, udt_name):
        values = _date_values(size, rng)
    elif _is_bool_type(data_type, udt_name):
        values = list(rng.choice([True, False], size=size))
    elif _is_integer_type(data_type, udt_name):
        values = list(rng.integers(1, 1000, size=size))
    elif _is_float_type(data_type, udt_name):
        values = list(np.round(rng.normal(100, 25, size=size), 2))
    elif role == "synthetic_identifier":
        values = [fake.bothify(text="SYN-########") for _ in range(size)]
    else:
        values = [f"CAT_{int(code):03d}" for code in rng.integers(1, 12, size=size)]

    if null_rate is not None and nullable:
        mask = rng.random(size) < float(null_rate)
    else:
        mask = _nullable_mask(size, nullable, rng)
    return _apply_nulls(values, mask)


def _table_size(table: dict, settings: Settings) -> int:
    source_count = int(table.get("row_count") or 0)
    if source_count <= 0:
        return settings.default_rows_per_table
    return min(max(source_count, 100), settings.default_rows_per_table)


def _foreign_key_values(table: dict, generated: dict[str, pd.DataFrame]) -> dict[str, list]:
    values: dict[str, list] = {}
    for fk in table.get("foreign_keys", []):
        ref_table = fk["foreign_table_name"]
        ref_column = fk["foreign_column_name"]
        if ref_table in generated and ref_column in generated[ref_table].columns:
            values[fk["column_name"]] = generated[ref_table][ref_column].dropna().tolist()
    return values


def _dependency_order(tables: list[dict]) -> list[dict]:
    names = {table["table_name"] for table in tables}
    ordered: list[dict] = []
    remaining = tables[:]
    while remaining:
        progressed = False
        generated_names = {table["table_name"] for table in ordered}
        for table in remaining[:]:
            refs = {
                fk["foreign_table_name"]
                for fk in table.get("foreign_keys", [])
                if fk["foreign_table_name"] in names
            }
            if refs.issubset(generated_names):
                ordered.append(table)
                remaining.remove(table)
                progressed = True
        if not progressed:
            ordered.extend(remaining)
            break
    return ordered


def generate_synthetic_data(
    metadata_path: Path,
    output_dir: Path,
    settings: Settings,
    include: Iterable[str] | None = None,
    exclude: Iterable[str] | None = None,
    model_path: Path | None = None,
) -> dict[str, Path]:
    metadata = read_json(metadata_path)
    ensure_dir(output_dir)
    rng = np.random.default_rng(settings.random_seed)
    fake = Faker("pt_BR")
    Faker.seed(settings.random_seed)

    include_list = list(include) if include else None
    exclude_list = list(exclude) if exclude else None
    generated: dict[str, pd.DataFrame] = {}
    written: dict[str, Path] = {}
    public_geo = _load_public_geo()
    model = read_json(model_path) if model_path and model_path.exists() else {}
    profiles = model.get("columns", {})

    tables = [
        table
        for table in metadata["tables"]
        if should_include_table(table, include_list, exclude_list)
    ]
    tables = _dependency_order(tables)

    manifest = []
    for table in tables:
        size = _table_size(table, settings)
        fk_values = _foreign_key_values(table, generated)
        primary_keys = table.get("primary_key", [])
        data = {
            column["column_name"]: _generate_column(
                column=column,
                size=size,
                rng=rng,
                fake=fake,
                primary_keys=primary_keys,
                fk_values=fk_values,
                public_geo=public_geo,
                model_profile=profiles.get(f"{table['table_name']}.{column['column_name']}"),
            )
            for column in table.get("columns", [])
        }
        frame = pd.DataFrame(data)
        generated[table["table_name"]] = frame
        path = output_dir / f"{table['table_name']}.csv"
        frame.to_csv(path, index=False)
        written[table["table_name"]] = path
        manifest.append(
            {
                "table_name": table["table_name"],
                "rows": len(frame),
                "columns": list(frame.columns),
                "file": str(path),
            }
        )
        LOGGER.info("Dados sinteticos gerados para %s: %s linhas", table["table_name"], len(frame))

    write_json(output_dir / "manifest.json", {"tables": manifest})
    return written
