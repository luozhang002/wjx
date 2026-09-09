from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from ..config import Settings, settings
from ..domain.schemas import LingxingMcpStatusRead

PROTOCOL_VERSION = "2025-03-26"
WRITE_PREFIXES = ("post_", "put_", "create_", "update_", "add_")
CACHE_SECONDS = 300


class LingxingMcpError(RuntimeError):
    pass


@dataclass(frozen=True)
class LingxingMcpConnection:
    url: str
    headers: dict[str, str]

    @classmethod
    def from_settings(cls, current: Settings = settings) -> LingxingMcpConnection:
        if current.lingxing_mcp_config_file:
            return cls._from_file(
                current.lingxing_mcp_config_file,
                current.lingxing_mcp_server_name,
            )
        url = os.getenv("LINGXING_MCP_URL", "").strip()
        key = os.getenv("LINGXING_MCP_KEY", "").strip()
        if not url or not key:
            raise LingxingMcpError("尚未配置领星 MCP")
        return cls(url=url, headers={"X-Mcp-Key": key})

    @classmethod
    def _from_file(cls, path: Path, server_name: str) -> LingxingMcpConnection:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            server = payload["mcpServers"][server_name]
            url = str(server["url"]).strip()
            headers = {
                str(key): str(value) for key, value in dict(server.get("headers", {})).items()
            }
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise LingxingMcpError("领星 MCP 配置文件格式无效") from exc
        if not url or not headers.get("X-Mcp-Key"):
            raise LingxingMcpError("领星 MCP 配置缺少 URL 或 X-Mcp-Key")
        return cls(url=url, headers=headers)


class LingxingMcpClient:
    def __init__(self, connection: LingxingMcpConnection, timeout_seconds: float = 30) -> None:
        self.connection = connection
        self.timeout_seconds = timeout_seconds

    @staticmethod
    def _rpc_payload(response: httpx.Response, expected_id: int) -> dict[str, Any]:
        if "text/event-stream" not in response.headers.get("content-type", ""):
            try:
                payload = response.json()
            except json.JSONDecodeError as exc:
                raise LingxingMcpError("领星 MCP 返回了无法解析的响应") from exc
            return payload if isinstance(payload, dict) else {}

        events: list[dict[str, Any]] = []
        for line in response.text.splitlines():
            if not line.startswith("data:"):
                continue
            try:
                event = json.loads(line[5:].strip())
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
        payload = next((event for event in events if event.get("id") == expected_id), None)
        if payload is None:
            raise LingxingMcpError("领星 MCP SSE 响应中缺少对应请求结果")
        return payload

    @staticmethod
    def _result(payload: dict[str, Any]) -> dict[str, Any]:
        error = payload.get("error")
        if isinstance(error, dict):
            message = str(error.get("message") or "MCP 调用失败")
            raise LingxingMcpError(message[:300])
        result = payload.get("result")
        return result if isinstance(result, dict) else {}

    @staticmethod
    def _decode_tool_content(result: dict[str, Any]) -> Any:
        structured = result.get("structuredContent")
        if structured is not None:
            return structured
        text_items: list[str] = []
        for item in result.get("content", []):
            if not isinstance(item, dict) or item.get("type") != "text":
                continue
            text = str(item.get("text", ""))
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                if text.strip():
                    text_items.append(text)
        return "\n".join(text_items) if text_items else None

    @staticmethod
    def _find_shop_list(value: Any) -> list[dict[str, Any]]:
        if isinstance(value, list):
            if value and isinstance(value[0], dict) and "profile_id" in value[0]:
                return value
            for item in value:
                found = LingxingMcpClient._find_shop_list(item)
                if found:
                    return found
        if isinstance(value, dict):
            for item in value.values():
                found = LingxingMcpClient._find_shop_list(item)
                if found:
                    return found
        return []

    def probe(self) -> LingxingMcpStatusRead:
        headers = {
            **self.connection.headers,
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
            initialize_response = client.post(
                self.connection.url,
                headers=headers,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": PROTOCOL_VERSION,
                        "capabilities": {},
                        "clientInfo": {"name": "amazon-ad-ops", "version": "0.1.0"},
                    },
                },
            )
            initialize_response.raise_for_status()
            initialize = self._result(self._rpc_payload(initialize_response, 1))
            session_id = initialize_response.headers.get("mcp-session-id")
            if session_id:
                headers["Mcp-Session-Id"] = session_id
            client.post(
                self.connection.url,
                headers=headers,
                json={"jsonrpc": "2.0", "method": "notifications/initialized"},
            ).raise_for_status()

            tools_response = client.post(
                self.connection.url,
                headers=headers,
                json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            )
            tools_response.raise_for_status()
            tools_result = self._result(self._rpc_payload(tools_response, 2))
            tools = [item for item in tools_result.get("tools", []) if isinstance(item, dict)]
            tool_names = {str(item.get("name", "")) for item in tools}
            write_tools = {name for name in tool_names if name.startswith(WRITE_PREFIXES)}

            shop_response = client.post(
                self.connection.url,
                headers=headers,
                json={
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "ad_auth_shops", "arguments": {}},
                },
            )
            shop_response.raise_for_status()
            shop_result = self._result(self._rpc_payload(shop_response, 3))
            if shop_result.get("isError"):
                raise LingxingMcpError("领星 MCP 店铺授权查询失败")
            shops = self._find_shop_list(self._decode_tool_content(shop_result))

        server_info = initialize.get("serverInfo", {})
        return LingxingMcpStatusRead(
            configured=True,
            reachable=True,
            server_name=str(server_info.get("name") or "lingxing-mcp"),
            server_version=str(server_info.get("version") or "unknown"),
            protocol_version=str(initialize.get("protocolVersion") or PROTOCOL_VERSION),
            tool_count=len(tool_names),
            read_tool_count=len(tool_names - write_tools),
            write_tool_count=len(write_tools),
            authorized_shop_count=len(shops),
            keyword_rank_available={
                "query_erp_keyword_ranking_asin",
                "query_erp_keyword_ranking_keyword",
            }.issubset(tool_names),
            sp_reports_available={
                "ad_campaign_report",
                "ad_campaign_keyword_report",
                "ad_campaign_search_term_report",
            }.issubset(tool_names),
            writes_enabled=False,
            checked_at=datetime.now(UTC),
            error=None,
        )

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        headers = {
            **self.connection.headers,
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
            initialize_response = client.post(
                self.connection.url,
                headers=headers,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": PROTOCOL_VERSION,
                        "capabilities": {},
                        "clientInfo": {"name": "amazon-ad-ops-assistant", "version": "0.1.0"},
                    },
                },
            )
            initialize_response.raise_for_status()
            self._result(self._rpc_payload(initialize_response, 1))
            session_id = initialize_response.headers.get("mcp-session-id")
            if session_id:
                headers["Mcp-Session-Id"] = session_id
            client.post(
                self.connection.url,
                headers=headers,
                json={"jsonrpc": "2.0", "method": "notifications/initialized"},
            ).raise_for_status()
            tool_response = client.post(
                self.connection.url,
                headers=headers,
                json={
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": name, "arguments": arguments or {}},
                },
            )
            tool_response.raise_for_status()
            result = self._result(self._rpc_payload(tool_response, 2))
            if result.get("isError"):
                raise LingxingMcpError(f"领星 MCP 工具调用失败：{name}")
            return self._decode_tool_content(result)


_cache_lock = threading.Lock()
_cached_at = 0.0
_cached_status: LingxingMcpStatusRead | None = None


def get_lingxing_mcp_status(*, refresh: bool = False) -> LingxingMcpStatusRead:
    global _cached_at, _cached_status

    if not settings.lingxing_mcp_configured:
        return LingxingMcpStatusRead(configured=False, reachable=False, writes_enabled=False)
    with _cache_lock:
        now = time.monotonic()
        if not refresh and _cached_status is not None and now - _cached_at < CACHE_SECONDS:
            return _cached_status
        try:
            connection = LingxingMcpConnection.from_settings()
            status = LingxingMcpClient(connection).probe()
        except LingxingMcpError as exc:
            status = LingxingMcpStatusRead(
                configured=True,
                reachable=False,
                writes_enabled=False,
                checked_at=datetime.now(UTC),
                error=str(exc)[:300],
            )
        except httpx.HTTPError:
            status = LingxingMcpStatusRead(
                configured=True,
                reachable=False,
                writes_enabled=False,
                checked_at=datetime.now(UTC),
                error="领星 MCP 网络连接失败",
            )
        _cached_status = status
        _cached_at = now
        return status
