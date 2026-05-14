from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config.settings import Settings
from src.utils.io import write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


REQUIRED_MODULES = ["pandas", "numpy", "faker", "sqlalchemy", "psycopg2", "fastapi", "mlxtend"]


def run_doctor(engine: Engine, settings: Settings) -> dict:
    checks = []
    for module in REQUIRED_MODULES:
        checks.append(
            {
                "check": f"python_module:{module}",
                "ok": importlib.util.find_spec(module) is not None,
            }
        )

    checks.extend(
        [
            {"check": ".env", "ok": Path(".env").exists()},
            {"check": "schema_metadata", "ok": Path("docs/schema_analysis/schema_metadata.json").exists()},
            {"check": "synthetic_manifest", "ok": Path("output/synthetic/manifest.json").exists()},
            {"check": "frontend_package", "ok": Path("frontend/package.json").exists()},
            {"check": "node", "ok": shutil.which("node") is not None},
            {"check": "npm", "ok": shutil.which("npm.cmd") is not None or shutil.which("npm") is not None},
        ]
    )

    try:
        with engine.connect() as conn:
            conn.execute(text("select 1"))
        db_ok = True
    except Exception as exc:  # noqa: BLE001
        db_ok = False
        LOGGER.warning("Conexao PostgreSQL indisponivel: %s", exc)

    checks.append(
        {
            "check": f"postgres:{settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}",
            "ok": db_ok,
        }
    )
    result = {
        "ok": all(item["ok"] for item in checks),
        "checks": checks,
    }
    write_json(Path("output/reports/doctor_report.json"), result)
    for item in checks:
        LOGGER.info("%s: %s", item["check"], "OK" if item["ok"] else "PENDENTE")
    return result
