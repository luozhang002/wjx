"""使用真实 Codex App Server 对运行中的 FastAPI WebSocket 做冒烟测试。"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import websockets


async def receive_until(socket: websockets.ClientConnection, message_type: str) -> dict:
    while True:
        message = json.loads(await asyncio.wait_for(socket.recv(), timeout=90))
        if message.get("type") in {"error", "fatal_error"}:
            raise RuntimeError(message.get("message", "桥接服务返回错误"))
        if message.get("type") == message_type:
            return message


async def main() -> None:
    root = Path(__file__).resolve().parents[2]
    async with websockets.connect("ws://127.0.0.1:8000/ws", max_size=4 * 1024 * 1024) as socket:
        ready = await receive_until(socket, "ready")
        print(f"ready models={len(ready.get('models', []))}")

        await socket.send(
            json.dumps(
                {
                    "type": "start_thread",
                    "cwd": str(root),
                    "sandbox": "read-only",
                    "approvalPolicy": "never",
                    "ephemeral": True,
                }
            )
        )
        thread = await receive_until(socket, "thread_started")
        print(f"thread={thread['threadId']}")

        await socket.send(
            json.dumps(
                {
                    "type": "prompt",
                    "text": "这是连通性测试。不要调用工具，只回复：CODEX_APP_SERVER_OK",
                    "effort": "low",
                }
            )
        )

        deltas: list[str] = []
        while True:
            message = json.loads(await asyncio.wait_for(socket.recv(), timeout=120))
            if message.get("type") in {"error", "fatal_error"}:
                raise RuntimeError(message.get("message", "桥接服务返回错误"))
            event = message.get("event", {}) if message.get("type") == "codex_event" else {}
            if event.get("method") == "item/agentMessage/delta":
                deltas.append(event.get("params", {}).get("delta", ""))
            if event.get("method") == "turn/completed":
                break

        answer = "".join(deltas).strip()
        print(f"answer={answer}")
        if "CODEX_APP_SERVER_OK" not in answer:
            raise RuntimeError("流式响应中没有出现预期标记")


if __name__ == "__main__":
    asyncio.run(main())
