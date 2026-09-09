"""将专用测试会话加入队列，并在其写入连接断开后安全删除。"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import websockets


async def receive_type(socket: websockets.ClientConnection, expected: str) -> dict:
    while True:
        message = json.loads(await asyncio.wait_for(socket.recv(), timeout=90))
        if message.get("type") in {"error", "fatal_error"}:
            raise RuntimeError(message.get("message", "桥接服务返回错误"))
        if message.get("type") == expected:
            return message


async def receive_turn_completed(socket: websockets.ClientConnection) -> None:
    while True:
        message = json.loads(await asyncio.wait_for(socket.recv(), timeout=120))
        if message.get("type") in {"error", "fatal_error"}:
            raise RuntimeError(message.get("message", "桥接服务返回错误"))
        event = message.get("event", {}) if message.get("type") == "codex_event" else {}
        if event.get("method") == "turn/completed":
            return


async def main() -> None:
    root = Path(__file__).resolve().parents[2]
    creator = await websockets.connect("ws://127.0.0.1:8000/ws", max_size=8 * 1024 * 1024)
    manager = None
    owner = None
    try:
        await receive_type(creator, "ready")
        await creator.send(
            json.dumps(
                {
                    "type": "start_thread",
                    "cwd": str(root),
                    "sandbox": "read-only",
                    "approvalPolicy": "never",
                }
            )
        )
        started = await receive_type(creator, "thread_started")
        test_thread_id = started["threadId"]
        print(f"created_test_thread={test_thread_id}")
        await creator.send(
            json.dumps(
                {
                    "type": "prompt",
                    "text": "这是会话删除测试。不要调用工具，只回复 OK。",
                    "effort": "low",
                }
            )
        )
        await receive_turn_completed(creator)
        print(f"persisted_test_thread={test_thread_id}")

        # 创建连接仍持有写入锁时，从另一连接请求删除。桥接服务必须先确认持久化的
        # 待删除状态，并在创建连接断开后自动完成。
        manager = await websockets.connect("ws://127.0.0.1:8000/ws", max_size=8 * 1024 * 1024)
        await receive_type(manager, "ready")
        await manager.send(
            json.dumps(
                {
                    "type": "delete_thread",
                    "threadId": test_thread_id,
                    "cwd": str(root),
                }
            )
        )
        pending = await receive_type(manager, "thread_delete_pending")
        if pending.get("threadId") != test_thread_id:
            raise RuntimeError("桥接服务将错误的会话加入了删除队列")
        print(f"pending_test_thread={test_thread_id}")

        await creator.close()
        removed = await receive_type(manager, "thread_removed")
        if removed.get("threadId") != test_thread_id or removed.get("mode") != "delete":
            raise RuntimeError("桥接服务返回了意外的会话删除结果")
        print(f"deleted_test_thread={test_thread_id}")

        # 连接删除自己正在运行的会话时，必须中断轮次、取消订阅，并把最终删除交给
        # 独立工作任务。
        owner = await websockets.connect("ws://127.0.0.1:8000/ws", max_size=8 * 1024 * 1024)
        await receive_type(owner, "ready")
        await owner.send(
            json.dumps(
                {
                    "type": "start_thread",
                    "cwd": str(root),
                    "sandbox": "read-only",
                    "approvalPolicy": "never",
                }
            )
        )
        owned_thread_id = (await receive_type(owner, "thread_started"))["threadId"]
        await owner.send(
            json.dumps(
                {
                    "type": "prompt",
                    "text": "这是运行中会话的安全删除测试，只回复 OK。",
                    "effort": "low",
                }
            )
        )
        await receive_type(owner, "turn_accepted")
        await owner.send(
            json.dumps(
                {
                    "type": "delete_thread",
                    "threadId": owned_thread_id,
                    "cwd": str(root),
                }
            )
        )
        owned_pending = await receive_type(owner, "thread_delete_pending")
        if owned_pending.get("threadId") != owned_thread_id:
            raise RuntimeError("桥接服务将错误的自有会话加入了删除队列")
        owned_removed = await receive_type(owner, "thread_removed")
        if owned_removed.get("threadId") != owned_thread_id:
            raise RuntimeError("自有会话未能完成安全删除")
        print(f"deleted_running_owned_thread={owned_thread_id}")
    finally:
        await creator.close()
        if manager is not None:
            await manager.close()
        if owner is not None:
            await owner.close()


if __name__ == "__main__":
    asyncio.run(main())
