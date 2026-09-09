from __future__ import annotations

import asyncio
import hmac
import secrets
import uuid
from pathlib import Path
from typing import Any

from fastapi import WebSocket


class BrowserBridgeDisconnected(RuntimeError):
    pass


class ChromeExtensionBridge:
    """FastAPI 与日常 Chrome 扩展之间的本机、令牌认证 RPC 通道。"""

    def __init__(self, token_path: Path):
        self.token_path = token_path
        self.token = self._load_or_create_token()
        self._socket: WebSocket | None = None
        self._send_lock = asyncio.Lock()
        self._state_lock = asyncio.Lock()
        self._pending: dict[str, asyncio.Future[dict[str, Any]]] = {}
        self.client_info: dict[str, Any] | None = None

    def _load_or_create_token(self) -> str:
        self.token_path.parent.mkdir(parents=True, exist_ok=True)
        if self.token_path.exists():
            token = self.token_path.read_text(encoding="utf-8").strip()
            if len(token) >= 32:
                self.token_path.chmod(0o600)
                return token
        token = secrets.token_urlsafe(32)
        self.token_path.write_text(token + "\n", encoding="utf-8")
        self.token_path.chmod(0o600)
        return token

    def validate_token(self, candidate: str) -> bool:
        return hmac.compare_digest(self.token, candidate)

    @property
    def connected(self) -> bool:
        return self._socket is not None

    async def attach(self, socket: WebSocket) -> None:
        async with self._state_lock:
            previous = self._socket
            self._socket = socket
            self.client_info = None
            if previous and previous is not socket:
                error = BrowserBridgeDisconnected("新的日常 Chrome 扩展连接已接管")
                for future in self._pending.values():
                    if not future.done():
                        future.set_exception(error)
                self._pending.clear()
        if previous and previous is not socket:
            try:
                await previous.close(code=1012, reason="新的 Chrome 扩展连接已接管")
            except RuntimeError:
                pass

    async def detach(self, socket: WebSocket) -> None:
        async with self._state_lock:
            if self._socket is not socket:
                return
            self._socket = None
            self.client_info = None
            error = BrowserBridgeDisconnected("日常 Chrome 扩展已断开")
            for future in self._pending.values():
                if not future.done():
                    future.set_exception(error)
            self._pending.clear()

    async def handle_message(self, socket: WebSocket, message: dict[str, Any]) -> None:
        if socket is not self._socket:
            return
        message_type = message.get("type")
        if message_type == "hello":
            self.client_info = {
                "clientId": message.get("clientId"),
                "version": message.get("version"),
                "userAgent": message.get("userAgent"),
            }
            await self._send(socket, {"type": "hello_ack", "connected": True})
            return
        if message_type == "ping":
            await self._send(socket, {"type": "pong"})
            return
        if message_type != "response":
            return
        request_id = str(message.get("id") or "")
        future = self._pending.get(request_id)
        if future and not future.done():
            future.set_result(message)

    async def request(
        self,
        action: str,
        params: dict[str, Any] | None = None,
        *,
        timeout: float = 60,
    ) -> dict[str, Any]:
        socket = self._socket
        if socket is None:
            raise BrowserBridgeDisconnected(
                "日常 Chrome 扩展未连接，请先在 Chrome 中加载本机扩展"
            )
        request_id = uuid.uuid4().hex
        future: asyncio.Future[dict[str, Any]] = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future
        try:
            await self._send(
                socket,
                {"type": "request", "id": request_id, "action": action, "params": params or {}},
            )
            response = await asyncio.wait_for(future, timeout=timeout)
        finally:
            self._pending.pop(request_id, None)
        if not response.get("ok"):
            raise RuntimeError(str(response.get("error") or "Chrome 扩展执行失败"))
        result = response.get("result")
        return result if isinstance(result, dict) else {}

    async def _send(self, socket: WebSocket, message: dict[str, Any]) -> None:
        async with self._send_lock:
            await socket.send_json(message)

    async def close(self) -> None:
        socket = self._socket
        if socket:
            await socket.close(code=1001, reason="服务停止")
            await self.detach(socket)
