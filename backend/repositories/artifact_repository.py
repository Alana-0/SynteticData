from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


class ArtifactRepository:
    """Le artefatos seguros gerados pelo pipeline.

    A API local nao consulta amostras reais sensiveis. Ela consome metadados,
    agregados, dados sinteticos e resultados de mineracao.
    """

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or Path(__file__).resolve().parents[2]
        self.schema_dir = self.root / "docs" / "schema_analysis"
        self.output_dir = self.root / "output"
        self.synthetic_dir = self.output_dir / "synthetic"
        self.validation_dir = self.output_dir / "validation"
        self.mining_dir = self.output_dir / "mining"
        self.public_health_dir = self.output_dir / "public_health" / "processed"

    def read_json(self, path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def read_csv(self, path: Path, limit: int | None = None) -> pd.DataFrame:
        if not path.exists():
            return pd.DataFrame()
        kwargs = {"nrows": limit} if limit else {}
        return pd.read_csv(path, **kwargs)

    def schema_metadata(self) -> dict[str, Any]:
        return self.read_json(self.schema_dir / "schema_metadata.json")

    def selected_tables(self) -> dict[str, Any]:
        return self.read_json(self.schema_dir / "selected_tables.json")

    def table_summary(self) -> pd.DataFrame:
        return self.read_csv(self.schema_dir / "table_summary.csv")

    def table_counts(self) -> pd.DataFrame:
        return self.read_csv(self.validation_dir / "table_counts.csv")

    def numeric_validation(self) -> pd.DataFrame:
        return self.read_csv(self.validation_dir / "numeric_validation.csv")

    def category_frequencies(self) -> pd.DataFrame:
        return self.read_csv(self.validation_dir / "synthetic_category_frequencies.csv")

    def association_rules(self) -> pd.DataFrame:
        return self.read_csv(self.mining_dir / "association_rules.csv")

    def frequent_itemsets(self) -> pd.DataFrame:
        return self.read_csv(self.mining_dir / "frequent_itemsets_apriori.csv")

    def mining_report(self) -> dict[str, Any]:
        return self.read_json(self.mining_dir / "mining_report.json")

    def synthetic_files(self) -> list[Path]:
        if not self.synthetic_dir.exists():
            return []
        return sorted(path for path in self.synthetic_dir.glob("*.csv") if path.name != "manifest.csv")

    def synthetic_manifest(self) -> dict[str, Any]:
        return self.read_json(self.synthetic_dir / "manifest.json")

    def read_synthetic_table(self, table_name: str, limit: int = 5000) -> pd.DataFrame:
        safe_name = Path(table_name).name
        return self.read_csv(self.synthetic_dir / f"{safe_name}.csv", limit=limit)

    def public_municipalities(self) -> pd.DataFrame:
        return self.read_csv(self.public_health_dir / "ibge_municipalities.csv")

    def public_states(self) -> pd.DataFrame:
        return self.read_csv(self.public_health_dir / "ibge_states.csv")

    def public_indicators(self) -> pd.DataFrame:
        return self.read_csv(self.public_health_dir / "public_health_indicators.csv")
