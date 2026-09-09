from __future__ import annotations

import asyncio
import contextlib
import json
import os
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .codex_client import CodexAppServer, CodexProcessExited, CodexProtocolError, EventHandler


@dataclass
class PendingDeletion:
    thread_id: str
    cwd: str
    requested_at: str
    last_error: str | None = None


ClientFactory = Callable[[str, Path, EventHandler], CodexAppServer]
WorkdirResolver = Callable[[str | None], Path]
Listener = Callable[[dict[str, Any]], Awaitable[None]]


def _is_active_writer(error: BaseException) -> bool:
    return "active writer" in str(error).lower()


def _is_missing_thread(error: BaseException) -> bool:
    message = str(error).lower()
    return any(
        marker in message
        for marker in (
            "thread not found",
            "no rollout found",
            "does not exist",
            "unknown thread",
        )
    )


class PendingDeletionManager:
    """持久化安全删除任务，并在会话写入锁释放后重试。"""

    def __init__(
        self,
        *,
        codex_bin: str,
        default_cwd: Path,
        queue_path: Path,
        resolve_workdir: WorkdirResolver,
        retry_interval: float = 2.0,
        client_factory: ClientFactory = CodexAppServer,
    ) -> None:
        self.codex_bin = codex_bin
        self.default_cwd = default_cwd
        self.queue_path = queue_path
        self.resolve_workdir = resolve_workdir
        self.retry_interval = retry_interval
        self.client_factory = client_factory
        self._items: dict[str, PendingDeletion] = {}
        self._listeners: set[Listener] = set()
        self._lock = asyncio.Lock()
        self._wake = asyncio.Event()
        self._worker: asyncio.Task[None] | None = None
        self._client: CodexAppServer | None = None
        self._closed = False

    async def start(self) -> None:
        if self._worker is not None:
            return
        self._closed = False
        await self._load()
        self._worker = asyncio.create_task(self._run(), name="pending-thread-deletions")
        if self._items:
            self._wake.set()

    async def close(self) -> None:
        self._closed = True
        self._wake.set()
        if self._worker is not None:
            self._worker.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._worker
            self._worker = None
        await self._close_client()

    def subscribe(self, listener: Listener) -> None:
        self._listeners.add(listener)

    def unsubscribe(self, listener: Listener) -> None:
        self._listeners.discard(listener)

    def pending_ids(self, workdir: Path | None = None) -> list[str]:
        expected = str(workdir.resolve()) if workdir else None
        return [
            item.thread_id
            for item in self._items.values()
            if expected is None or item.cwd == expected
        ]

    def is_pending(self, thread_id: str) -> bool:
        return thread_id in self._items

    async def enqueue(self, thread_id: str, workdir: Path) -> bool:
        resolved_workdir = self.resolve_workdir(str(workdir))
        created = False
        async with self._lock:
            if thread_id not in self._items:
                self._items[thread_id] = PendingDeletion(
                    thread_id=thread_id,
                    cwd=str(resolved_workdir),
                    requested_at=datetime.now(UTC).isoformat(),
                )
                self._persist_locked()
                created = True
        await self._broadcast(
            {
                "type": "thread_delete_pending",
                "threadId": thread_id,
                "cwd": str(resolved_workdir),
            }
        )
        self._wake.set()
        return created

    async def complete(self, thread_id: str, *, removed_active_thread: bool = False) -> bool:
        """完成由所属 WebSocket 连接删除的队列项。"""
        async with self._lock:
            item = self._items.pop(thread_id, None)
            if item is None:
                return False
            self._persist_locked()
        await self._broadcast(
            {
                "type": "thread_removed",
                "mode": "delete",
                "threadId": thread_id,
                "removedActiveThread": removed_active_thread,
                "completedFromQueue": True,
            }
        )
        return True

    async def _load(self) -> None:
        if not self.queue_path.exists():
            return
        try:
            payload = json.loads(self.queue_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"无法读取待删除队列: {self.queue_path}") from exc
        loaded: dict[str, PendingDeletion] = {}
        for raw in payload.get("items", []):
            try:
                thread_id = str(raw["thread_id"]).strip()
                workdir = self.resolve_workdir(str(raw["cwd"]))
                if not thread_id:
                    continue
                loaded[thread_id] = PendingDeletion(
                    thread_id=thread_id,
                    cwd=str(workdir),
                    requested_at=str(raw["requested_at"]),
                    last_error=str(raw["last_error"]) if raw.get("last_error") else None,
                )
            except (KeyError, TypeError, ValueError):
                continue
        self._items = loaded

    def _persist_locked(self) -> None:
        if not self._items:
            with contextlib.suppress(FileNotFoundError):
                self.queue_path.unlink()
            return
        self.queue_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.queue_path.with_suffix(f"{self.queue_path.suffix}.tmp")
        payload = {
            "version": 1,
            "items": [asdict(item) for item in self._items.values()],
        }
        temp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temp_path, self.queue_path)

    async def _broadcast(self, payload: dict[str, Any]) -> None:
        if not self._listeners:
            return
        await asyncio.gather(
            *(listener(payload) for listener in tuple(self._listeners)),
            return_exceptions=True,
        )
        # 已关闭的 WebSocket 会在端点的 finally 块中取消注册；在此之前，发送失败
        # 不应影响删除队列继续处理。

    async def _run(self) -> None:
        while not self._closed:
            await self._wake.wait()
            self._wake.clear()
            while self._items and not self._closed:
                for item in list(self._items.values()):
                    if self._closed:
                        break
                    outcome, detail = await self._attempt(item)
                    if outcome == "deleted":
                        await self._complete(item)
                    elif outcome == "failed":
                        await self._fail(item, detail or "无法安全删除该会话")
                    else:
                        await self._remember_error(item.thread_id, detail)
                if not self._items or self._closed:
                    break
                try:
                    await asyncio.wait_for(self._wake.wait(), timeout=self.retry_interval)
                except TimeoutError:
                    pass
                self._wake.clear()
            if not self._items:
                await self._close_client()

    async def _attempt(self, item: PendingDeletion) -> tuple[str, str | None]:
        loaded = False
        try:
            client = await self._get_client()
            stored = await client.request(
                "thread/read",
                {"threadId": item.thread_id, "includeTurns": False},
                timeout=30,
            )
            stored_cwd = stored.get("thread", {}).get("cwd")
            if not stored_cwd:
                return "failed", "无法确认会话所属的工作目录"
            resolved_stored_cwd = self.resolve_workdir(str(stored_cwd))
            if str(resolved_stored_cwd) != item.cwd:
                return "failed", "会话工作目录与待删除记录不一致"

            await client.request(
                "thread/resume",
                {"threadId": item.thread_id, "cwd": item.cwd},
                timeout=30,
            )
            loaded = True
            await client.request("thread/delete", {"threadId": item.thread_id}, timeout=30)
            return "deleted", None
        except CodexProtocolError as exc:
            if _is_active_writer(exc):
                return "pending", str(exc)
            if _is_missing_thread(exc):
                # 排队期间会话可能已被其他 Codex 客户端删除；按删除成功收敛本地状态。
                return "deleted", None
            # 未知协议错误继续保留在持久化队列中并允许重试，后续 CLI 版本或临时的
            # 会话存储错误可能自行恢复。
            return "pending", str(exc)
        except (CodexProcessExited, FileNotFoundError, TimeoutError) as exc:
            await self._close_client()
            return "pending", str(exc)
        except (KeyError, TypeError, ValueError) as exc:
            return "failed", str(exc)
        finally:
            if loaded and self._client is not None:
                with contextlib.suppress(CodexProtocolError, CodexProcessExited, TimeoutError):
                    await self._client.request(
                        "thread/unsubscribe",
                        {"threadId": item.thread_id},
                        timeout=15,
                    )

    async def _get_client(self) -> CodexAppServer:
        if self._client is not None:
            return self._client

        async def ignore_event(_event: dict[str, Any]) -> None:
            return None

        client = self.client_factory(self.codex_bin, self.default_cwd, ignore_event)
        try:
            await client.start()
        except Exception:
            await client.close()
            raise
        self._client = client
        return client

    async def _close_client(self) -> None:
        client = self._client
        self._client = None
        if client is not None:
            await client.close()

    async def _remember_error(self, thread_id: str, detail: str | None) -> None:
        if not detail:
            return
        async with self._lock:
            item = self._items.get(thread_id)
            if item is None or item.last_error == detail:
                return
            item.last_error = detail
            self._persist_locked()

    async def _complete(self, item: PendingDeletion) -> None:
        await self.complete(item.thread_id)

    async def _fail(self, item: PendingDeletion, message: str) -> None:
        async with self._lock:
            if self._items.pop(item.thread_id, None) is None:
                return
            self._persist_locked()
        await self._broadcast(
            {
                "type": "thread_delete_failed",
                "threadId": item.thread_id,
                "message": message,
            }
        )
