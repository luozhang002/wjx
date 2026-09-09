#!/usr/bin/env python3
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_env() -> dict[str, str]:
    env = os.environ.copy()
    env_file = ROOT / ".env"
    if not env_file.exists():
        return env
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    return env


def main() -> int:
    backend = ROOT / ".venv" / "bin" / "uvicorn"
    if not backend.exists():
        print("缺少本地依赖，请先运行 make setup", file=sys.stderr)
        return 2
    env = load_env()
    processes = [
        subprocess.Popen(
            [
                str(backend),
                "app.main:app",
                "--reload",
                "--host",
                "127.0.0.1",
                "--port",
                "8002",
            ],
            cwd=ROOT / "backend",
            env=env,
        ),
        subprocess.Popen(["npm", "run", "dev"], cwd=ROOT / "frontend", env=env),
    ]

    def stop(*_: object) -> None:
        for process in processes:
            if process.poll() is None:
                process.terminate()

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    try:
        while all(process.poll() is None for process in processes):
            time.sleep(0.25)
    finally:
        stop()
        for process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
    return next((process.returncode or 1 for process in processes if process.returncode), 0)


if __name__ == "__main__":
    sys.exit(main())
