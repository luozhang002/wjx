from __future__ import annotations

from typing import Literal

from ..domain.schemas import ConnectorStatusRead
from .codex_cli import probe_codex
from .lingxing_mcp import get_lingxing_mcp_status
from .lingxing_openapi import probe_lingxing_openapi
from .sellersprite_agent import probe_sellersprite

ConnectorKey = Literal["lingxing_openapi", "lingxing_mcp", "sellersprite", "codex"]


def _lingxing_mcp_connector(*, refresh: bool) -> ConnectorStatusRead:
    status = get_lingxing_mcp_status(refresh=refresh)
    if status.reachable:
        state = "ready"
        detail = f"{status.tool_count} 个工具 · {status.authorized_shop_count} 个授权店铺"
    elif status.configured:
        state = "partial"
        detail = status.error or "已配置但连接失败"
    else:
        state = "not_configured"
        detail = "尚未配置 MCP Key"
    return ConnectorStatusRead(
        key="lingxing_mcp",
        label="领星 MCP",
        configured=status.configured,
        reachable=status.reachable,
        status=state,
        detail=detail,
        action_label="重新检测" if status.configured else "检测连接",
        checked_at=status.checked_at,
        metadata={
            "server_name": status.server_name,
            "server_version": status.server_version,
            "protocol_version": status.protocol_version,
            "tool_count": status.tool_count,
            "read_tool_count": status.read_tool_count,
            "write_tool_count": status.write_tool_count,
            "authorized_shop_count": status.authorized_shop_count,
            "keyword_rank_available": status.keyword_rank_available,
            "sp_reports_available": status.sp_reports_available,
            "writes_enabled": status.writes_enabled,
        },
        error=status.error,
    )


def get_connector_status(key: ConnectorKey, *, refresh: bool = False) -> ConnectorStatusRead:
    if key == "lingxing_openapi":
        return probe_lingxing_openapi(perform_request=refresh)
    if key == "lingxing_mcp":
        return _lingxing_mcp_connector(refresh=refresh)
    if key == "sellersprite":
        return probe_sellersprite()
    return probe_codex()


def list_connector_statuses() -> list[ConnectorStatusRead]:
    return [
        get_connector_status("lingxing_openapi"),
        get_connector_status("lingxing_mcp"),
        get_connector_status("sellersprite"),
        get_connector_status("codex"),
    ]
