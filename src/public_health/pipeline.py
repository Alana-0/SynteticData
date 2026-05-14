from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.utils.io import ensure_dir, write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


def extract_public_health(output_dir: Path = Path("output/public_health/raw")) -> dict:
    ensure_dir(output_dir)
    manifest = {
        "status": "prepared",
        "note": "Camada preparada para coleta de dados publicos de saude sem dados sensiveis.",
        "sources": [],
    }
    write_json(output_dir / "manifest.json", manifest)
    LOGGER.info("Camada de extracao publica preparada em %s", output_dir)
    return manifest


def transform_public_health(
    raw_dir: Path = Path("output/public_health/raw"),
    output_dir: Path = Path("output/public_health/processed"),
) -> dict:
    ensure_dir(output_dir)
    frame = pd.DataFrame(
        columns=["periodo", "uf", "municipio", "indicador", "valor_agregado"]
    )
    frame.to_csv(output_dir / "public_health_indicators.csv", index=False)
    result = {
        "status": "prepared",
        "input": str(raw_dir),
        "output": str(output_dir / "public_health_indicators.csv"),
    }
    write_json(output_dir / "transform_report.json", result)
    LOGGER.info("Camada de transformacao publica preparada em %s", output_dir)
    return result


def load_public_health(processed_dir: Path = Path("output/public_health/processed")) -> dict:
    result = {
        "status": "prepared",
        "note": "Carga de dados publicos agregados preparada para integracao futura com PostgreSQL/API.",
        "input": str(processed_dir),
    }
    write_json(Path("output/public_health/load_report.json"), result)
    LOGGER.info("Camada de carga publica preparada.")
    return result
