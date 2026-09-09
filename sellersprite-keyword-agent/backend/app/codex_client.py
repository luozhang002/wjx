from __future__ import annotations

import asyncio
import contextlib
import json
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any


JsonObject = dict[str, Any]
EventHandler = Callable[[JsonObject], Awaitable[None]]
STDIO_STREAM_LIMIT = 16 * 1024 * 1024


class CodexProtocolError(RuntimeError):
    def __init__(self, error: JsonObject):
        super().__init__(error.get("message", "Codex App Server 请求失败"))
        self.error = error


class CodexProcessExited(RuntimeError):
    pass


class CodexAppServer:
    """支持实验性 dynamicTools 的 Codex App Server JSONL 客户端。"""

    def __init__(self, binary: str, cwd: Path, on_event: EventHandler):
        self.binary = binary
        self.cwd = cwd
        self.on_event = on_event
        self.process: asyncio.subprocess.Process | None = None
        self._next_id = 1
        self._pending: dict[int, asyncio.Future[JsonObject]] = {}
        self._write_lock = asyncio.Lock()
        self._reader_task: asyncio.Task[None] | None = None
        self._stderr_task: asyncio.Task[None] | None = None
        self._closed = False

    async def start(self) -> JsonObject:
        self.process = await asyncio.create_subprocess_exec(
            self.binary,
            "app-server",
            "--listen",
            "stdio://",
            cwd=str(self.cwd),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            limit=STDIO_STREAM_LIMIT,
        )
        self._reader_task = asyncio.create_task(self._read_stdout())
        self._stderr_task = asyncio.create_task(self._read_stderr())
        initialized = await self.request(
            "initialize",
            {
                "clientInfo": {
                    "name": "sellersprite_keyword_agent",
                    "title": "卖家精灵关键词代理",
                    "version": "0.2.0",
                },
                "capabilities": {"experimentalApi": True},
            },
            timeout=30,
        )
        await self.notify("initialized", {})
        return initialized

    async def request(
        self,
        method: str,
        params: JsonObject | None = None,
        *,
        timeout: float = 60,
    ) -> JsonObject:
        request_id = self._next_id
        self._next_id += 1
        future: asyncio.Future[JsonObject] = asyncio.get_running_loop().create_future()
        self._pending[request_id] = future
        await self._send({"method": method, "id": request_id, "params": params or {}})
        try:
            return await asyncio.wait_for(future, timeout)
        finally:
            self._pending.pop(request_id, None)

    async def notify(self, method: str, params: JsonObject | None = None) -> None:
        await self._send({"method": method, "params": params or {}})

    async def respond(self, request_id: int | str, result: JsonObject) -> None:
        await self._send({"id": request_id, "result": result})

    async def _send(self, message: JsonObject) -> None:
        if self._closed or self.process is None or self.process.stdin is None:
            raise CodexProcessExited("Codex App Server 未运行")
        payload = (json.dumps(message, ensure_ascii=False) + "\n").encode()
        async with self._write_lock:
            self.process.stdin.write(payload)
            await self.process.stdin.drain()

    async def _read_stdout(self) -> None:
        assert self.process is not None and self.process.stdout is not None
        try:
            while line := await self.process.stdout.readline():
                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    continue
                request_id = message.get("id")
                if request_id is not None and ("result" in message or "error" in message):
                    future = self._pending.get(request_id)
                    if future and not future.done():
                        if "error" in message:
                            future.set_exception(CodexProtocolError(message["error"]))
                        else:
                            future.set_result(message.get("result") or {})
                    continue
                await self.on_event(message)
        except asyncio.CancelledError:
            raise
        finally:
            if self.process and not self._closed:
                return_code = await self.process.wait()
                error = CodexProcessExited(f"Codex App Server 已退出，退出码：{return_code}")
                for future in self._pending.values():
                    if not future.done():
                        future.set_exception(error)

    async def _read_stderr(self) -> None:
        assert self.process is not None and self.process.stderr is not None
        try:
            while line := await self.process.stderr.readline():
                await self.on_event(
                    {
                        "method": "bridge/log",
                        "params": {"text": line.decode(errors="replace").rstrip()},
                    }
                )
        except asyncio.CancelledError:
            raise

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self.process and self.process.stdin:
            self.process.stdin.close()
            with contextlib.suppress(BrokenPipeError, ConnectionResetError):
                await self.process.stdin.wait_closed()
        if self.process and self.process.returncode is None:
            self.process.terminate()
            try:
                await asyncio.wait_for(self.process.wait(), timeout=3)
            except TimeoutError:
                self.process.kill()
                await self.process.wait()
        for task in (self._reader_task, self._stderr_task):
            if task and not task.done():
                task.cancel()
        for task in (self._reader_task, self._stderr_task):
            if task:
                with contextlib.suppress(asyncio.CancelledError):
                    await task

    async def __aenter__(self) -> "CodexAppServer":
        await self.start()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()
