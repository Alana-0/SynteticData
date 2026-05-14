from __future__ import annotations

import subprocess
import sys


def run_api(host: str = "localhost", port: int = 8000) -> None:
    command = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.api.main:app",
        "--host",
        host,
        "--port",
        str(port),
        "--reload",
    ]
    raise SystemExit(subprocess.call(command))
