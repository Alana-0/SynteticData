from __future__ import annotations

from pathlib import Path

from src.utils.io import ensure_dir, read_json, write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


def train_generator(
    profiles_path: Path = Path("training/profiles/column_profiles.json"),
    output_dir: Path = Path("training/models"),
) -> dict:
    profiles = read_json(profiles_path)
    ensure_dir(output_dir)
    model = {
        "version": "1.0",
        "description": "Modelo gerador sintetico baseado em agregados seguros.",
        "columns": {},
    }
    for key, profile in profiles.get("columns", {}).items():
        kind = profile.get("kind")
        model_profile = {
            "kind": kind,
            "null_rate": profile.get("null_rate", 0),
        }
        if kind == "numeric":
            model_profile.update(
                {
                    "mean": profile.get("mean"),
                    "stddev": profile.get("stddev"),
                    "min": profile.get("min"),
                    "max": profile.get("max"),
                }
            )
        elif kind == "categorical":
            categories = profile.get("categories") or []
            total_probability = sum(float(item.get("probability") or 0) for item in categories) or 1
            model_profile["categories"] = [
                {
                    "value": item["value"],
                    "probability": float(item.get("probability") or 0) / total_probability,
                }
                for item in categories
            ]
            model_profile["values_masked"] = profile.get("values_masked", True)
        elif kind == "date":
            model_profile.update({"min": profile.get("min"), "max": profile.get("max")})
        elif kind == "json":
            model_profile["template"] = "{}"
        model["columns"][key] = model_profile
    write_json(output_dir / "synthetic_model.json", model)
    (output_dir / "model_report.md").write_text(
        f"# Modelo Gerador Sintetico\n\nColunas modeladas: {len(model['columns'])}\n",
        encoding="utf-8",
    )
    LOGGER.info("Modelo gerador salvo em %s", output_dir)
    return model
