from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from backend.services.analytics_service import AnalyticsService
from src.utils.io import ensure_dir, write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


def _write_records_csv(path: Path, records: list[dict]) -> None:
    ensure_dir(path.parent)
    pd.DataFrame(records).to_csv(path, index=False)


def _bar_chart(records: list[dict], label_key: str, value_key: str, path: Path, title: str) -> None:
    if not records:
        return
    frame = pd.DataFrame(records).head(30)
    if label_key not in frame.columns or value_key not in frame.columns:
        return
    plt.figure(figsize=(11, 5))
    plt.bar(frame[label_key].astype(str), frame[value_key])
    plt.title(title)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()


def export_analytics(
    analytics_dir: Path = Path("output/analytics"),
    dashboards_dir: Path = Path("output/dashboards"),
    reports_dir: Path = Path("output/reports"),
) -> dict:
    service = AnalyticsService()
    ensure_dir(analytics_dir)
    ensure_dir(dashboards_dir)
    ensure_dir(reports_dir)

    summary = service.summary()
    age = service.age_distribution()
    gender = service.gender_distribution()
    procedures = service.procedures()
    diagnostics = service.diagnostics()
    geography = service.geography()
    temporal = service.temporal_evolution()
    synthetic_vs_public = service.synthetic_vs_public(limit=500)
    quality = service.quality_metrics(limit=1000)
    integrity = service.integrity()
    quality_summary = service.quality_summary()
    rules = service.association_rules(page=1, page_size=500)

    write_json(analytics_dir / "summary.json", summary)
    write_json(analytics_dir / "integrity.json", integrity)
    write_json(analytics_dir / "quality_summary.json", quality_summary)
    write_json(analytics_dir / "association_rules.json", rules)
    _write_records_csv(analytics_dir / "age_distribution.csv", age)
    _write_records_csv(analytics_dir / "gender_distribution.csv", gender)
    _write_records_csv(analytics_dir / "procedures.csv", procedures)
    _write_records_csv(analytics_dir / "diagnostics.csv", diagnostics)
    _write_records_csv(analytics_dir / "geography.csv", geography)
    _write_records_csv(analytics_dir / "temporal_evolution.csv", temporal)
    _write_records_csv(analytics_dir / "synthetic_vs_public.csv", synthetic_vs_public)
    _write_records_csv(analytics_dir / "quality_metrics.csv", quality)
    _write_records_csv(analytics_dir / "association_rules.csv", rules.get("items", []))

    _bar_chart(age, "range", "count", dashboards_dir / "age_distribution.png", "Distribuicao de idade")
    _bar_chart(gender, "label", "count", dashboards_dir / "gender_distribution.png", "Distribuicao de sexo")
    _bar_chart(procedures, "label", "count", dashboards_dir / "procedures.png", "Procedimentos frequentes")
    _bar_chart(diagnostics, "label", "count", dashboards_dir / "diagnostics.png", "Diagnosticos frequentes")
    _bar_chart(geography, "label", "count", dashboards_dir / "geography.png", "Distribuicao geografica publica")

    report_path = reports_dir / "analytics_report.md"
    report_path.write_text(
        "\n".join(
            [
                "# Relatorio Analitico Local",
                "",
                "Este relatorio utiliza apenas dados sinteticos e agregados seguros.",
                "",
                f"- Tabelas analisadas: {summary.get('tables_analyzed', 0)}",
                f"- Colunas analisadas: {summary.get('columns_analyzed', 0)}",
                f"- Registros sinteticos: {summary.get('synthetic_rows', 0)}",
                f"- Tabelas validadas: {summary.get('tables_validated', 0)}",
                f"- Regras de associacao: {summary.get('association_rules', 0)}",
                f"- Chaves estrangeiras mapeadas: {integrity.get('foreign_keys', 0)}",
                "",
            ]
        ),
        encoding="utf-8",
    )

    LOGGER.info("Exportacoes analiticas salvas em %s, %s e %s", analytics_dir, dashboards_dir, reports_dir)
    return {
        "analytics_dir": str(analytics_dir),
        "dashboards_dir": str(dashboards_dir),
        "reports_dir": str(reports_dir),
    }
