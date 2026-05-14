from __future__ import annotations

from typing import Any
from unicodedata import normalize

import pandas as pd

from backend.analytics.metrics import incidence_record, percentage_difference
from backend.repositories.artifact_repository import ArtifactRepository


AGE_PATTERNS = ("idade", "age")
GENDER_PATTERNS = ("sexo", "genero", "gender")
PROCEDURE_PATTERNS = ("proced", "procedimento")
DIAGNOSTIC_PATTERNS = ("diag", "cid")
DATE_PATTERNS = ("data", "dt_", "date")
CITY_PATTERNS = ("municip", "cidade")
STATE_PATTERNS = ("uf", "estado")
UNIT_PATTERNS = ("unidade", "estabelecimento")
ATTENDANCE_PATTERNS = ("atendimento", "atend", "consulta")


def _matches(column: str, patterns: tuple[str, ...]) -> bool:
    normalized = column.lower()
    return any(pattern in normalized for pattern in patterns)


def _plain(value: str) -> str:
    return normalize("NFKD", value).encode("ascii", "ignore").decode("ascii").lower()


def _records(frame: pd.DataFrame, limit: int = 100) -> list[dict[str, Any]]:
    if frame.empty:
        return []
    clean = frame.head(limit).where(pd.notna(frame), None)
    return clean.to_dict(orient="records")


class AnalyticsService:
    def __init__(self, repository: ArtifactRepository | None = None) -> None:
        self.repository = repository or ArtifactRepository()

    def summary(self) -> dict[str, Any]:
        metadata = self.repository.schema_metadata()
        manifest = self.repository.synthetic_manifest()
        validation = self.repository.read_json(self.repository.validation_dir / "validation_report.json")
        mining = self.repository.mining_report()
        validation = self.repository.read_json(self.repository.validation_dir / "validation_report.json")
        public_municipalities = self.repository.public_municipalities()
        public_states = self.repository.public_states()
        tables = metadata.get("tables", [])
        synthetic_tables = manifest.get("tables", [])
        return {
            "schemas": len(metadata.get("schemas", [])),
            "tables_analyzed": len(tables),
            "columns_analyzed": sum(len(table.get("columns", [])) for table in tables),
            "synthetic_tables": len(synthetic_tables),
            "synthetic_rows": sum(int(table.get("rows") or 0) for table in synthetic_tables),
            "tables_validated": validation.get("tables_validated", 0),
            "numeric_metrics": validation.get("numeric_metrics", 0),
            "mining_transactions": mining.get("transactions", 0),
            "association_rules": mining.get("rules", 0),
            "public_states": int(len(public_states)),
            "public_municipalities": int(len(public_municipalities)),
            "quality_score": validation.get("quality", {}).get("overall_score", 0),
            "referential_integrity_issues": validation.get("referential_integrity_issues", 0),
        }

    def quality_summary(self) -> dict[str, Any]:
        validation = self.repository.read_json(self.repository.validation_dir / "validation_report.json")
        return {
            "quality": validation.get("quality", {}),
            "referential_integrity_issues": validation.get("referential_integrity_issues", 0),
            "tables_validated": validation.get("tables_validated", 0),
            "numeric_metrics": validation.get("numeric_metrics", 0),
        }

    def table_relevance(self, limit: int = 30) -> list[dict[str, Any]]:
        frame = self.repository.table_summary()
        if frame.empty:
            return []
        return _records(frame.sort_values("relevance_score", ascending=False), limit)

    def synthetic_vs_public(self, limit: int = 100) -> list[dict[str, Any]]:
        frame = self.repository.table_counts()
        if frame.empty:
            return []
        frame = frame.sort_values("synthetic_count", ascending=False).head(limit).copy()
        frame["percentage_difference"] = frame.apply(
            lambda row: percentage_difference(float(row["synthetic_count"]), float(row["real_count"])),
            axis=1,
        )
        frame["coherence"] = frame["percentage_difference"].abs().map(
            lambda value: "alta" if value <= 20 else "media" if value <= 60 else "baixa"
        )
        return _records(frame, limit)

    def quality_metrics(self, limit: int = 200) -> list[dict[str, Any]]:
        frame = self.repository.numeric_validation()
        if frame.empty:
            return []
        cols = ["table_name", "column_name", "metric", "real_value", "synthetic_value"]
        return _records(frame[[col for col in cols if col in frame.columns]], limit)

    def data_quality(self) -> dict[str, Any]:
        validation = self.repository.read_json(self.repository.validation_dir / "validation_report.json")
        counts = self.repository.table_counts()
        return {
            "summary": validation,
            "table_counts": _records(counts.sort_values("synthetic_count", ascending=False), 200)
            if not counts.empty
            else [],
        }

    def integrity(self) -> dict[str, Any]:
        metadata = self.repository.schema_metadata()
        tables = metadata.get("tables", [])
        return {
            "tables": len(tables),
            "primary_key_tables": sum(1 for table in tables if table.get("primary_key")),
            "foreign_keys": sum(len(table.get("foreign_keys", [])) for table in tables),
            "constraints": sum(len(table.get("checks", [])) for table in tables),
        }

    def association_rules(self, page: int = 1, page_size: int = 50) -> dict[str, Any]:
        frame = self.repository.association_rules()
        if frame.empty:
            return {"items": [], "page": page, "page_size": page_size, "total": 0}
        start = max(page - 1, 0) * page_size
        end = start + page_size
        if "lift" in frame.columns:
            frame = frame.sort_values(["lift", "confidence", "support"], ascending=False)
        return {
            "items": _records(frame.iloc[start:end], page_size),
            "page": page,
            "page_size": page_size,
            "total": len(frame),
        }

    def _distribution_by_patterns(
        self,
        patterns: tuple[str, ...],
        limit: int = 50,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        outputs = []
        for file in self.repository.synthetic_files():
            frame = self.repository.read_synthetic_table(file.stem, limit=5000)
            for column in frame.columns:
                if _matches(column, patterns):
                    series = frame[column].fillna("__NULL__").astype(str)
                    if category:
                        series = series[series.str.contains(category, case=False, na=False)]
                    counts = series.value_counts().head(limit)
                    outputs.extend(
                        {
                            "table_name": file.stem,
                            "column_name": column,
                            "label": str(label),
                            "count": int(count),
                        }
                        for label, count in counts.items()
                    )
                    if outputs:
                        return outputs
        return outputs

    def _incidence_by_patterns(
        self,
        patterns: tuple[str, ...],
        limit: int = 30,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        values = self._distribution_by_patterns(patterns, limit=limit, category=category)
        total = sum(item["count"] for item in values) or 1
        return [
            {
                **item,
                **incidence_record(item["label"], item["count"], total),
            }
            for item in values
        ]

    def incidence_diagnostics(self, category: str | None = None) -> list[dict[str, Any]]:
        return self._incidence_by_patterns(DIAGNOSTIC_PATTERNS, category=category)

    def incidence_procedures(self, category: str | None = None) -> list[dict[str, Any]]:
        return self._incidence_by_patterns(PROCEDURE_PATTERNS, category=category)

    def incidence_demographics(self) -> dict[str, list[dict[str, Any]]]:
        gender = self.gender_distribution()
        age = self.age_distribution()
        gender_total = sum(item["count"] for item in gender) or 1
        age_total = sum(item["count"] for item in age) or 1
        return {
            "gender": [{**item, **incidence_record(item["label"], item["count"], gender_total)} for item in gender],
            "age": [{**item, **incidence_record(item["range"], item["count"], age_total)} for item in age],
            "geography": self.incidence_geographic(),
        }

    def incidence_temporal(self) -> list[dict[str, Any]]:
        values = self.temporal_evolution()
        total = sum(item["count"] for item in values) or 1
        return [{**item, **incidence_record(item["period"], item["count"], total)} for item in values]

    def incidence_geographic(self, uf: str | None = None, municipality: str | None = None) -> list[dict[str, Any]]:
        values = self.geography(uf=uf, municipality=municipality)
        total = sum(item["count"] for item in values) or 1
        return [{**item, **incidence_record(item["label"], item["count"], total)} for item in values]

    def age_distribution(self) -> list[dict[str, Any]]:
        for file in self.repository.synthetic_files():
            frame = self.repository.read_synthetic_table(file.stem, limit=20000)
            for column in frame.columns:
                if _matches(column, AGE_PATTERNS):
                    series = pd.to_numeric(frame[column], errors="coerce").dropna()
                    if series.empty:
                        continue
                    bins = [0, 12, 18, 30, 45, 60, 75, 120]
                    labels = ["0-12", "13-18", "19-30", "31-45", "46-60", "61-75", "76+"]
                    grouped = pd.cut(series, bins=bins, labels=labels, include_lowest=True).value_counts()
                    return [
                        {"range": str(label), "count": int(grouped.get(label, 0))}
                        for label in labels
                    ]
        return []

    def gender_distribution(self) -> list[dict[str, Any]]:
        return self._distribution_by_patterns(GENDER_PATTERNS)

    def procedures(self, category: str | None = None) -> list[dict[str, Any]]:
        return self._distribution_by_patterns(PROCEDURE_PATTERNS, category=category)

    def diagnostics(self, category: str | None = None) -> list[dict[str, Any]]:
        return self._distribution_by_patterns(DIAGNOSTIC_PATTERNS, category=category)

    def geography(self, uf: str | None = None, municipality: str | None = None) -> list[dict[str, Any]]:
        public_indicators = self.repository.public_indicators()
        if not public_indicators.empty:
            filtered = public_indicators[
                public_indicators["indicador"].astype(str).str.contains("municipios", case=False, na=False)
            ]
            if not filtered.empty:
                if uf and "uf_sigla" in filtered.columns:
                    filtered = filtered[filtered["uf_sigla"].astype(str).str.upper() == uf.upper()]
                if municipality:
                    municipalities = self.repository.public_municipalities()
                    needle = _plain(municipality)
                    municipalities = municipalities[
                        municipalities["municipio_nome"].astype(str).map(_plain).str.contains(
                            needle, na=False, regex=False
                        )
                    ]
                    return [
                        {
                            "label": str(row["municipio_nome"]),
                            "count": 1,
                            "uf_nome": row.get("uf_nome"),
                            "regiao_nome": row.get("regiao_nome"),
                            "source": "IBGE",
                        }
                        for _, row in municipalities.head(50).iterrows()
                    ]
                label_col = "uf_sigla" if "uf_sigla" in filtered.columns else "regiao_nome"
                return [
                    {
                        "label": str(row[label_col]),
                        "count": int(row["valor_agregado"]),
                        "regiao_nome": row.get("regiao_nome"),
                        "uf_nome": row.get("uf_nome"),
                        "source": "IBGE",
                    }
                    for _, row in filtered.iterrows()
                ]
        values = self._distribution_by_patterns(CITY_PATTERNS, limit=50)
        return values or self._distribution_by_patterns(STATE_PATTERNS, limit=50)

    def public_municipalities(self, page: int = 1, page_size: int = 100) -> dict[str, Any]:
        frame = self.repository.public_municipalities()
        if frame.empty:
            return {"items": [], "page": page, "page_size": page_size, "total": 0}
        start = max(page - 1, 0) * page_size
        end = start + page_size
        return {
            "items": _records(frame.iloc[start:end], page_size),
            "page": page,
            "page_size": page_size,
            "total": len(frame),
        }

    def temporal_evolution(self) -> list[dict[str, Any]]:
        for file in self.repository.synthetic_files():
            frame = self.repository.read_synthetic_table(file.stem, limit=20000)
            for column in frame.columns:
                if _matches(column, DATE_PATTERNS):
                    dates = pd.to_datetime(frame[column], errors="coerce").dropna()
                    if dates.empty:
                        continue
                    grouped = dates.dt.to_period("M").astype(str).value_counts().sort_index()
                    return [
                        {"period": str(period), "count": int(count)}
                        for period, count in grouped.items()
                    ]
        return []

    def analytical_tables(self, page: int = 1, page_size: int = 50) -> dict[str, Any]:
        frame = self.repository.table_summary()
        if frame.empty:
            return {"items": [], "page": page, "page_size": page_size, "total": 0}
        start = max(page - 1, 0) * page_size
        end = start + page_size
        return {
            "items": _records(frame.iloc[start:end], page_size),
            "page": page,
            "page_size": page_size,
            "total": len(frame),
        }
