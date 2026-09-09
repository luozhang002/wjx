import asyncio
from pathlib import Path
from typing import Any

import pytest

from app.browser_bridge import BrowserBridgeDisconnected, ChromeExtensionBridge


class FakeSocket:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []
        self.closed: list[tuple[int, str]] = []

    async def send_json(self, message: dict[str, Any]) -> None:
        self.sent.append(message)

    async def close(self, code: int, reason: str) -> None:
        self.closed.append((code, reason))


async def test_bridge_round_trip_and_handshake(tmp_path: Path) -> None:
    bridge = ChromeExtensionBridge(tmp_path / "bridge-token")
    socket = FakeSocket()
    await bridge.attach(socket)  # type: ignore[arg-type]

    await bridge.handle_message(  # type: ignore[arg-type]
        socket,
        {"type": "hello", "clientId": "daily-chrome", "version": "0.1.0"},
    )
    assert socket.sent[-1] == {"type": "hello_ack", "connected": True}
    assert bridge.client_info == {
        "clientId": "daily-chrome",
        "version": "0.1.0",
        "userAgent": None,
    }

    pending = asyncio.create_task(bridge.request("status", timeout=1))
    await asyncio.sleep(0)
    request = socket.sent[-1]
    assert request["action"] == "status"

    await bridge.handle_message(  # type: ignore[arg-type]
        socket,
        {
            "type": "response",
            "id": request["id"],
            "ok": True,
            "result": {"authenticated": True},
        },
    )
    assert await pending == {"authenticated": True}


async def test_replacement_disconnects_pending_request(tmp_path: Path) -> None:
    bridge = ChromeExtensionBridge(tmp_path / "bridge-token")
    first = FakeSocket()
    second = FakeSocket()
    await bridge.attach(first)  # type: ignore[arg-type]
    pending = asyncio.create_task(bridge.request("scrape", timeout=1))
    await asyncio.sleep(0)

    await bridge.attach(second)  # type: ignore[arg-type]

    with pytest.raises(BrowserBridgeDisconnected, match="接管"):
        await pending
    assert first.closed == [(1012, "新的 Chrome 扩展连接已接管")]
    assert bridge.connected is True


def test_bridge_token_is_persistent_and_private(tmp_path: Path) -> None:
    path = tmp_path / "bridge-token"
    first = ChromeExtensionBridge(path)
    second = ChromeExtensionBridge(path)

    assert first.token == second.token
    assert first.validate_token(second.token)
    assert not first.validate_token("wrong")
    assert path.stat().st_mode & 0o777 == 0o600
