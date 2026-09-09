from __future__ import annotations

import asyncio
import contextlib
import json
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any


JsonObject = dict[str, Any]
EventHandler = Callable[[JsonObject], Awaitable[None]]

# App Server 每行使用一个 JSON 对象。命令输出、差异内容和恢复的会话历史可能让单行
# 远大于 asyncio 默认的 64 KiB 流限制。
STDIO_STREAM_LIMIT = 16 * 1024 * 1024


class CodexProtocolError(RuntimeError):
    """Codex App Server 协议返回的错误。"""

    def __init__(self, error: JsonObject):
        super().__init__(error.get("message", "Codex App Server 请求失败"))
        self.error = error


class CodexProcessExited(RuntimeError):
    """请求尚未完成时 App Server 进程已经退出。"""


class CodexAppServer:
    """用于 `codex app-server --listen stdio://` 的轻量异步 JSONL 客户端。"""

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
        if self.process is not None:
            raise RuntimeError("Codex App Server 已经启动")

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
        self._reader_task = asyncio.create_task(self._read_stdout(), name="codex-stdout")
        self._stderr_task = asyncio.create_task(self._read_stderr(), name="codex-stderr")

        initialized = await self.request(
            "initialize",
            {
                "clientInfo": {
                    "name": "fastapi_react_codex_demo",
                    "title": "FastAPI React Codex 演示",
                    "version": "0.1.0",
                },
                "capabilities": {"experimentalApi": False},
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
        """响应 App Server 主动发起的请求，例如审批请求。"""
        await self._send({"id": request_id, "result": result})

    async def respond_error(
        self,
        request_id: int | str,
        code: int,
        message: str,
    ) -> None:
        await self._send({"id": request_id, "error": {"code": code, "message": message}})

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
                    await self.on_event(
                        {"method": "bridge/log", "params": {"stream": "stdout", "text": line.decode(errors="replace")}}
                    )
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

                # App Server 发出的通知和请求都会转发给浏览器。请求包含界面必须响应的
                # ID，例如命令执行审批。
                await self.on_event(message)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            await self.on_event(
                {"method": "bridge/error", "params": {"message": f"读取 Codex 输出失败: {exc}"}}
            )
            # 标准输出分帧失败后，继续写入请求会让调用方永久等待无法读取的响应。
            # 终止子进程，使待处理请求尽快失败，并让浏览器可以重新连接。
            if self.process.returncode is None:
                with contextlib.suppress(ProcessLookupError):
                    self.process.terminate()
        finally:
            if not self._closed:
                return_code = await self.process.wait()
                error = CodexProcessExited(f"Codex App Server 已退出，退出码：{return_code}")
                for future in self._pending.values():
                    if not future.done():
                        future.set_exception(error)
                await self.on_event(
                    {"method": "bridge/exited", "params": {"returnCode": return_code}}
                )

    async def _read_stderr(self) -> None:
        assert self.process is not None and self.process.stderr is not None
        try:
            while line := await self.process.stderr.readline():
                await self.on_event(
                    {
                        "method": "bridge/log",
                        "params": {"stream": "stderr", "text": line.decode(errors="replace").rstrip()},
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

        error = CodexProcessExited("Codex App Server 连接已关闭")
        for future in self._pending.values():
            if not future.done():
                future.set_exception(error)
        self._pending.clear()

    async def __aenter__(self) -> "CodexAppServer":
        await self.start()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()
