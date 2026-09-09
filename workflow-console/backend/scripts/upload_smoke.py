"""上传真实文件、附加到轮次，并验证 Codex 能够读取。"""

from __future__ import annotations

import asyncio
import contextlib
import json
from pathlib import Path

import httpx
import websockets


async def receive_type(socket: websockets.ClientConnection, expected: str) -> dict:
    while True:
        message = json.loads(await asyncio.wait_for(socket.recv(), timeout=120))
        if message.get("type") in {"error", "fatal_error"}:
            raise RuntimeError(message.get("message", "桥接服务返回错误"))
        if message.get("type") == expected:
            return message


async def main() -> None:
    root = Path(__file__).resolve().parents[2]
    fixture = root / ".env.example"
    artifact: dict | None = None
    try:
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000") as client:
            response = await client.post(
                "/api/files",
                data={"cwd": str(root)},
                files={"file": (fixture.name, fixture.read_bytes(), "text/plain")},
            )
            response.raise_for_status()
            artifact = response.json()
            print(f"uploaded={artifact['relativePath']} bytes={artifact['size']}")

        async with websockets.connect("ws://127.0.0.1:8000/ws", max_size=8 * 1024 * 1024) as socket:
            await receive_type(socket, "ready")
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
            await receive_type(socket, "thread_started")
            await socket.send(
                json.dumps(
                    {
                        "type": "prompt",
                        "text": "读取附件，只回复文件中第一个非注释配置行，不要添加代码块或解释。",
                        "effort": "low",
                        "attachments": [artifact],
                    }
                )
            )

            deltas: list[str] = []
            while True:
                message = json.loads(await asyncio.wait_for(socket.recv(), timeout=180))
                if message.get("type") in {"error", "fatal_error"}:
                    raise RuntimeError(message.get("message", "桥接服务返回错误"))
                event = message.get("event", {}) if message.get("type") == "codex_event" else {}
                if event.get("method") == "item/agentMessage/delta":
                    deltas.append(event.get("params", {}).get("delta", ""))
                if event.get("method") == "turn/completed":
                    break

            answer = "".join(deltas).strip()
            print(f"answer={answer}")
            if "CODEX_BIN=codex" not in answer:
                raise RuntimeError("Codex 未返回上传文件中的预期内容")
    finally:
        if artifact:
            uploaded_path = Path(artifact["path"])
            uploaded_path.unlink(missing_ok=True)
            with contextlib.suppress(OSError):
                uploaded_path.parent.rmdir()


if __name__ == "__main__":
    asyncio.run(main())
