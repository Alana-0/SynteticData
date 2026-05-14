from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config.settings import Settings
from src.database.connection import quote_identifier
from src.parser.selector import should_include_table
from src.utils.io import ensure_dir, read_json, write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


NUMERIC_ROLES = {"age", "blood_pressure", "numeric"}
CATEGORICAL_ROLES = {"sex", "diagnosis", "procedure", "exam", "unit", "classification", "categorical"}
DATE_TYPES = {"date", "timestamp without time zone", "timestamp with time zone", "timestamp"}


def _referential_integrity(metadata: dict, synthetic_dir: Path) -> list[dict]:
    frames: dict[str, pd.DataFrame] = {}
    issues = []
    for table in metadata.get("tables", []):
        path = synthetic_dir / f"{table['table_name']}.csv"
        if path.exists():
            try:
                cols = set()
                for fk in table.get("foreign_keys", []):
                    cols.add(fk["column_name"])
                for pk in table.get("primary_key", []):
                    cols.add(pk)
                if cols:
                    frames[table["table_name"]] = pd.read_csv(path, usecols=lambda col: col in cols)
            except Exception as exc:  # noqa: BLE001
                issues.append({"table_name": table["table_name"], "issue": f"read_error: {exc}"})

    for table in metadata.get("tables", []):
        table_name = table["table_name"]
        frame = frames.get(table_name)
        if frame is None:
            continue
        for fk in table.get("foreign_keys", []):
            ref_table = fk["foreign_table_name"]
            ref_column = fk["foreign_column_name"]
            fk_column = fk["column_name"]
            ref_frame = frames.get(ref_table)
            if ref_frame is None or fk_column not in frame.columns or ref_column not in ref_frame.columns:
                continue
            fk_values = set(frame[fk_column].dropna().astype(str))
            ref_values = set(ref_frame[ref_column].dropna().astype(str))
            missing = fk_values - ref_values
            if missing:
                issues.append(
                    {
                        "table_name": table_name,
                        "column_name": fk_column,
                        "foreign_table_name": ref_table,
                        "foreign_column_name": ref_column,
                        "missing_references": len(missing),
                    }
                )
    return issues


def _quality_score(count_rows: list[dict], numeric_rows: list[dict], fk_issues: list[dict]) -> dict:
    count_score = 1.0
    if count_rows:
        ratios = []
        for row in count_rows:
            real = int(row.get("real_count") or 0)
            synthetic = int(row.get("synthetic_count") or 0)
            if real <= 0:
                ratios.append(1.0 if synthetic >= 0 else 0.0)
            else:
                ratios.append(max(0.0, 1.0 - abs(real - synthetic) / max(real, synthetic, 1)))
        count_score = sum(ratios) / len(ratios)

    numeric_score = 1.0
    comparable = [
        row
        for row in numeric_rows
        if row.get("metric") == "mean"
        and row.get("real_value") is not None
        and row.get("synthetic_value") is not None
    ]
    if comparable:
        similarities = []
        for row in comparable:
            real = abs(float(row["real_value"]))
            synthetic = abs(float(row["synthetic_value"]))
            denom = max(real, synthetic, 1.0)
            similarities.append(max(0.0, 1.0 - abs(real - synthetic) / denom))
        numeric_score = sum(similarities) / len(similarities)

    fk_score = 1.0 if not fk_issues else max(0.0, 1.0 - min(len(fk_issues), 100) / 100)
    overall = (0.35 * count_score) + (0.45 * numeric_score) + (0.20 * fk_score)
    return {
        "overall_score": round(overall * 100, 2),
        "count_score": round(count_score * 100, 2),
        "numeric_score": round(numeric_score * 100, 2),
        "referential_integrity_score": round(fk_score * 100, 2),
    }


def _safe_numeric_aggregate(engine: Engine, schema: str, table: str, column: str) -> dict:
    sql = f"""
        select
            count(*) as total,
            count({quote_identifier(column)}) as non_null,
            avg({quote_identifier(column)}::numeric) as mean,
            stddev({quote_identifier(column)}::numeric) as stddev,
            min({quote_identifier(column)}::numeric) as min,
            max({quote_identifier(column)}::numeric) as max
        from {quote_identifier(schema)}.{quote_identifier(table)}
    """
    with engine.connect() as conn:
        row = conn.execute(text(sql)).mappings().one()
    return {key: (float(value) if value is not None else None) for key, value in dict(row).items()}


def _frame_numeric_aggregate(frame: pd.DataFrame, column: str) -> dict:
    series = pd.to_numeric(frame[column], errors="coerce")
    return {
        "total": int(len(series)),
        "non_null": int(series.notna().sum()),
        "mean": float(series.mean()) if series.notna().any() else None,
        "stddev": float(series.std()) if series.notna().sum() > 1 else None,
        "min": float(series.min()) if series.notna().any() else None,
        "max": float(series.max()) if series.notna().any() else None,
    }


def _category_frequency(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    counts = frame[column].fillna("__NULL__").value_counts(normalize=True).head(10)
    return pd.DataFrame(
        {
            "category_label": [f"category_{idx + 1:03d}" for idx in range(len(counts))],
            "frequency": counts.values,
        }
    )


def _plot_numeric_comparison(rows: list[dict], output_dir: Path) -> None:
    numeric = pd.DataFrame(rows)
    if numeric.empty:
        return
    mean_rows = numeric[numeric["metric"] == "mean"]
    if mean_rows.empty:
        return
    plt.figure(figsize=(10, 5))
    labels = mean_rows["table_column"]
    x = range(len(labels))
    plt.bar([value - 0.2 for value in x], mean_rows["real_value"], width=0.4, label="real agregado")
    plt.bar([value + 0.2 for value in x], mean_rows["synthetic_value"], width=0.4, label="sintetico")
    plt.xticks(list(x), labels, rotation=45, ha="right")
    plt.ylabel("media")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "numeric_mean_comparison.png", dpi=150)
    plt.close()


def validate_synthetic_data(
    engine: Engine,
    metadata_path: Path,
    synthetic_dir: Path,
    settings: Settings,
    include: Iterable[str] | None = None,
    exclude: Iterable[str] | None = None,
) -> dict:
    output_dir = ensure_dir(Path("output/validation"))
    metadata = read_json(metadata_path)
    include_list = list(include) if include else None
    exclude_list = list(exclude) if exclude else None
    tables = [
        table
        for table in metadata["tables"]
        if should_include_table(table, include_list, exclude_list)
    ]

    count_rows = []
    numeric_rows = []
    category_outputs = []

    for table in tables:
        table_name = table["table_name"]
        csv_path = synthetic_dir / f"{table_name}.csv"
        if not csv_path.exists():
            continue
        frame = pd.read_csv(csv_path)
        count_rows.append(
            {
                "table_name": table_name,
                "real_count": int(table.get("row_count") or 0),
                "synthetic_count": int(len(frame)),
            }
        )
        for column in table.get("columns", []):
            column_name = column["column_name"]
            role = column.get("semantic_role")
            data_type = (column.get("data_type") or "").lower()
            if column_name not in frame.columns:
                continue
            if role in NUMERIC_ROLES and data_type not in DATE_TYPES:
                try:
                    real_stats = _safe_numeric_aggregate(
                        engine, settings.source_schema, table_name, column_name
                    )
                except Exception as exc:  # noqa: BLE001
                    LOGGER.warning("Agregado numerico real indisponivel %s.%s: %s", table_name, column_name, exc)
                    real_stats = {}
                synthetic_stats = _frame_numeric_aggregate(frame, column_name)
                for metric in ("mean", "stddev", "min", "max", "non_null"):
                    numeric_rows.append(
                        {
                            "table_name": table_name,
                            "column_name": column_name,
                            "table_column": f"{table_name}.{column_name}",
                            "metric": metric,
                            "real_value": real_stats.get(metric),
                            "synthetic_value": synthetic_stats.get(metric),
                        }
                    )
            if role in CATEGORICAL_ROLES:
                frequencies = _category_frequency(frame, column_name)
                frequencies.insert(0, "column_name", column_name)
                frequencies.insert(0, "table_name", table_name)
                category_outputs.append(frequencies)

    counts = pd.DataFrame(count_rows)
    numeric = pd.DataFrame(numeric_rows)
    categories = pd.concat(category_outputs, ignore_index=True) if category_outputs else pd.DataFrame()
    fk_issues = _referential_integrity(metadata, synthetic_dir)
    quality = _quality_score(count_rows, numeric_rows, fk_issues)

    counts.to_csv(output_dir / "table_counts.csv", index=False)
    numeric.to_csv(output_dir / "numeric_validation.csv", index=False)
    categories.to_csv(output_dir / "synthetic_category_frequencies.csv", index=False)
    pd.DataFrame(fk_issues).to_csv(output_dir / "referential_integrity_issues.csv", index=False)
    _plot_numeric_comparison(numeric_rows, output_dir)

    report = {
        "privacy_note": "Relatorio contem somente agregados e categorias sinteticas rotuladas.",
        "tables_validated": len(count_rows),
        "numeric_metrics": len(numeric_rows),
        "category_frequency_rows": int(len(categories)),
        "referential_integrity_issues": len(fk_issues),
        "quality": quality,
    }
    write_json(output_dir / "validation_report.json", report)
    with (output_dir / "validation_report.md").open("w", encoding="utf-8") as file:
        file.write("# Relatorio de Validacao\n\n")
        file.write("Este relatorio evita amostras reais e valores identificaveis.\n\n")
        file.write(f"- Tabelas validadas: {report['tables_validated']}\n")
        file.write(f"- Metricas numericas: {report['numeric_metrics']}\n")
        file.write(f"- Frequencias sinteticas: {report['category_frequency_rows']}\n")
        file.write(f"- Problemas de integridade referencial: {report['referential_integrity_issues']}\n")
        file.write(f"- Score geral: {quality['overall_score']}\n")
    LOGGER.info("Validacao salva em %s", output_dir)
    return report
