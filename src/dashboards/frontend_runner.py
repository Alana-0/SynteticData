from __future__ import annotations

import os
import subprocess
from pathlib import Path


def run_frontend(port: int = 5173, api_url: str = "http://localhost:8000") -> None:
    frontend_dir = Path("frontend")
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    env = os.environ.copy()
    env["VITE_API_URL"] = api_url
    env["PORT"] = str(port)
    command = [npm_cmd, "run", "dev", "--", "--host", "localhost", "--port", str(port)]
    raise SystemExit(subprocess.call(command, cwd=frontend_dir, env=env))
