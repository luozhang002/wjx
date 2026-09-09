"""通过 FastAPI 桥接服务冒烟测试历史列表与会话恢复。"""

from __future__ import annotations

import asyncio
import json

import websockets


async def receive_type(socket: websockets.ClientConnection, expected: str) -> dict:
    while True:
        message = json.loads(await asyncio.wait_for(socket.recv(), timeout=90))
        if message.get("type") in {"error", "fatal_error"}:
            raise RuntimeError(message.get("message", "桥接服务返回错误"))
        if message.get("type") == expected:
            return message


async def main() -> None:
    async with websockets.connect("ws://127.0.0.1:8000/ws", max_size=8 * 1024 * 1024) as socket:
        ready = await receive_type(socket, "ready")
        cwd = ready["defaultCwd"]
        await socket.send(json.dumps({"type": "list_threads", "cwd": cwd}))
        listing = await receive_type(socket, "thread_list")
        threads = listing.get("threads", [])
        print(f"history_count={len(threads)} next_cursor={bool(listing.get('nextCursor'))}")

        if not threads:
            print("resume=skipped（当前工作区没有持久化会话）")
            return

        selected = threads[0]
        await socket.send(
            json.dumps(
                {
                    "type": "resume_thread",
                    "threadId": selected["id"],
                    "cwd": selected.get("cwd") or cwd,
                }
            )
        )
        resumed = await receive_type(socket, "thread_started")
        history = resumed.get("historyThread") or {}
        item_count = sum(len(turn.get("items", [])) for turn in history.get("turns", []))
        if resumed.get("threadId") != selected["id"]:
            raise RuntimeError("恢复的会话与选中的历史记录不一致")
        print(f"resumed={resumed['threadId']} restored_items={item_count}")


if __name__ == "__main__":
    asyncio.run(main())
