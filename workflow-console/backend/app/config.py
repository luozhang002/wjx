from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path


def _csv_env(name: str, default: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in os.getenv(name, default).split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    codex_bin: str
    default_cwd: Path
    allowed_roots: tuple[Path, ...]
    cors_origins: tuple[str, ...]
    delete_queue_path: Path | None = None

    @classmethod
    def from_env(cls) -> "Settings":
        demo_root = Path(__file__).resolve().parents[2]
        workspace = Path(os.getenv("CODEX_DEFAULT_CWD", demo_root)).expanduser().resolve()
        roots = tuple(
            Path(value).expanduser().resolve()
            for value in _csv_env("CODEX_ALLOWED_ROOTS", str(workspace))
        )
        configured_bin = os.getenv("CODEX_BIN", "codex")
        codex_bin = shutil.which(configured_bin) or configured_bin
        configured_queue = os.getenv("CODEX_DELETE_QUEUE_PATH")
        delete_queue_path = (
            Path(configured_queue).expanduser().resolve()
            if configured_queue
            else workspace / ".codex-app-server" / "pending-deletions.json"
        )
        return cls(
            codex_bin=codex_bin,
            default_cwd=workspace,
            allowed_roots=roots,
            cors_origins=_csv_env("CODEX_CORS_ORIGINS", "http://localhost:5173"),
            delete_queue_path=delete_queue_path,
        )

    def resolve_workdir(self, requested: str | None) -> Path:
        workdir = Path(requested).expanduser().resolve() if requested else self.default_cwd
        if not workdir.is_dir():
            raise ValueError(f"工作目录不存在或不是文件夹: {workdir}")
        if not any(workdir == root or workdir.is_relative_to(root) for root in self.allowed_roots):
            roots = ", ".join(str(root) for root in self.allowed_roots)
            raise ValueError(f"工作目录不在允许范围内。允许的根目录: {roots}")
        return workdir


settings = Settings.from_env()
