from __future__ import annotations

from pathlib import Path

from src.utils.io import ensure_dir, read_json, write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


def _safe_json(path: Path) -> dict:
    return read_json(path) if path.exists() else {}


def generate_final_report(output_dir: Path = Path("output/reports")) -> dict:
    ensure_dir(output_dir)
    schema = _safe_json(Path("docs/schema_analysis/schema_metadata.json"))
    validation = _safe_json(Path("output/validation/validation_report.json"))
    mining = _safe_json(Path("output/mining/mining_report.json"))
    public_load = _safe_json(Path("output/public_health/load_report.json"))
    analytics = _safe_json(Path("output/analytics/summary.json"))
    model = _safe_json(Path("training/models/synthetic_model.json"))

    summary = {
        "tables_analyzed": len(schema.get("tables", [])),
        "columns_analyzed": sum(len(table.get("columns", [])) for table in schema.get("tables", [])),
        "synthetic_rows": analytics.get("synthetic_rows", 0),
        "public_health_schema": public_load.get("schema"),
        "public_health_tables": public_load.get("tables", {}),
        "quality": validation.get("quality", {}),
        "referential_integrity_issues": validation.get("referential_integrity_issues", 0),
        "mining_transactions": mining.get("transactions", 0),
        "association_rules": mining.get("rules", 0),
        "model_columns": len(model.get("columns", {})),
    }
    write_json(output_dir / "final_report.json", summary)
    lines = [
        "# Relatorio Final do Projeto",
        "",
        "Este relatorio consolida apenas metadados, dados sinteticos e agregados seguros.",
        "",
        f"- Tabelas analisadas: {summary['tables_analyzed']}",
        f"- Colunas analisadas: {summary['columns_analyzed']}",
        f"- Registros sinteticos: {summary['synthetic_rows']}",
        f"- Colunas modeladas no gerador: {summary['model_columns']}",
        f"- Score geral de qualidade: {summary['quality'].get('overall_score', 'N/D')}",
        f"- Problemas de integridade referencial: {summary['referential_integrity_issues']}",
        f"- Transacoes mineradas: {summary['mining_transactions']}",
        f"- Regras de associacao: {summary['association_rules']}",
        "",
        "## Dados Publicos",
        "",
        f"- Schema: {summary['public_health_schema']}",
        f"- Tabelas: {summary['public_health_tables']}",
        "",
        "## Produto Final",
        "",
        "Pipeline Python, schema sintetico PostgreSQL, ETL publico IBGE, API FastAPI, frontend React e relatorios analiticos locais.",
    ]
    (output_dir / "final_report.md").write_text("\n".join(lines), encoding="utf-8")
    LOGGER.info("Relatorio final salvo em %s", output_dir)
    return summary
