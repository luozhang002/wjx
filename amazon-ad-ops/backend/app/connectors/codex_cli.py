from __future__ import annotations

import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from ..config import Settings, settings
from ..domain.schemas import ConnectorStatusRead


def _resolve_binary(command: str) -> str | None:
    candidate = Path(command).expanduser()
    if candidate.is_absolute():
        return str(candidate) if candidate.is_file() else None
    return shutil.which(command)


def _run(command: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        capture_output=True,
        check=False,
        stdin=subprocess.DEVNULL,
        text=True,
        timeout=timeout,
    )


def probe_codex(current: Settings = settings) -> ConnectorStatusRead:
    checked_at = datetime.now(UTC)
    binary = _resolve_binary(current.codex_bin)
    if binary is None:
        return ConnectorStatusRead(
            key="codex",
            label="Codex 决策引擎",
            configured=False,
            reachable=False,
            status="not_configured",
            detail="未找到 Codex CLI，请先安装或配置 CODEX_BIN",
            action_label="检测连接",
            checked_at=checked_at,
            metadata={"installed": False, "authenticated": False},
        )

    try:
        version_result = _run([binary, "--version"], timeout=5)
        login_result = _run([binary, "login", "status"], timeout=10)
    except subprocess.TimeoutExpired:
        return ConnectorStatusRead(
            key="codex",
            label="Codex 决策引擎",
            configured=True,
            reachable=False,
            status="partial",
            detail="Codex CLI 检测超时",
            action_label="重新检测",
            checked_at=checked_at,
            metadata={"installed": True, "authenticated": False},
            error="Codex CLI 检测超时",
        )
    except OSError:
        return ConnectorStatusRead(
            key="codex",
            label="Codex 决策引擎",
            configured=True,
            reachable=False,
            status="partial",
            detail="Codex CLI 无法启动",
            action_label="重新检测",
            checked_at=checked_at,
            metadata={"installed": True, "authenticated": False},
            error="Codex CLI 无法启动",
        )

    version = (version_result.stdout or version_result.stderr).strip().splitlines()
    version_text = version[0][:100] if version else "Codex CLI"
    authenticated = login_result.returncode == 0
    auth_output = (login_result.stdout or login_result.stderr).strip().lower()
    auth_mode = (
        "ChatGPT" if "chatgpt" in auth_output else "API Key" if "api key" in auth_output else None
    )
    if not authenticated:
        return ConnectorStatusRead(
            key="codex",
            label="Codex 决策引擎",
            configured=True,
            reachable=False,
            status="partial",
            detail="Codex CLI 已安装，但尚未登录",
            action_label="重新检测",
            checked_at=checked_at,
            metadata={
                "installed": True,
                "authenticated": False,
                "version": version_text,
                "decision_enabled": current.codex_configured,
            },
            error="请先执行 codex login",
        )

    decision_note = "结构化决策已启用" if current.codex_configured else "自动决策执行仍保持关闭"
    return ConnectorStatusRead(
        key="codex",
        label="Codex 决策引擎",
        configured=True,
        reachable=True,
        status="ready",
        detail=f"{version_text} · 已登录 · {decision_note}",
        action_label="重新检测",
        checked_at=checked_at,
        metadata={
            "installed": True,
            "authenticated": True,
            "auth_mode": auth_mode,
            "version": version_text,
            "decision_enabled": current.codex_configured,
            "probe_command": "codex login status",
        },
    )
