from __future__ import annotations

import asyncio
import contextlib
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .codex_client import CodexAppServer, CodexProtocolError
from .config import settings
from .deletions import PendingDeletionManager
from .uploads import MAX_UPLOAD_BYTES, build_turn_inputs, resolve_uploaded_file, save_upload


deletion_manager = PendingDeletionManager(
    codex_bin=settings.codex_bin,
    default_cwd=settings.default_cwd,
    queue_path=settings.delete_queue_path
    or settings.default_cwd / ".codex-app-server" / "pending-deletions.json",
    resolve_workdir=settings.resolve_workdir,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await deletion_manager.start()
    try:
        yield
    finally:
        await deletion_manager.close()


app = FastAPI(
    title="Codex App Server 桥接服务",
    version="0.1.0",
    description="通过 FastAPI 和 WebSocket 桥接本机 Codex App Server 的 JSONL 协议。",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def _codex_version() -> str | None:
    try:
        process = await asyncio.create_subprocess_exec(
            settings.codex_bin,
            "--version",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        stdout, _ = await asyncio.wait_for(process.communicate(), timeout=5)
        return stdout.decode().strip() if process.returncode == 0 else None
    except (FileNotFoundError, TimeoutError):
        return None


@app.get("/api/health")
async def health() -> dict[str, Any]:
    version = await _codex_version()
    return {
        "ok": version is not None,
        "codexVersion": version,
        "codexBinary": settings.codex_bin,
    }


@app.get("/api/config")
async def config() -> dict[str, Any]:
    return {
        "defaultCwd": str(settings.default_cwd),
        "allowedRoots": [str(path) for path in settings.allowed_roots],
        "maxUploadBytes": MAX_UPLOAD_BYTES,
    }


@app.post("/api/files")
async def upload_file(
    file: UploadFile = File(...),
    cwd: str = Form(""),
) -> dict[str, Any]:
    try:
        workdir = settings.resolve_workdir(_optional(cwd))
        return await save_upload(file, workdir)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/files/preview")
async def preview_file(path: str, cwd: str = "") -> FileResponse:
    """以内联方式返回已上传文件，同时禁止访问任意本机路径。"""
    try:
        workdir = settings.resolve_workdir(_optional(cwd))
        uploaded_file = resolve_uploaded_file(workdir, path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return FileResponse(
        uploaded_file,
        filename=uploaded_file.name,
        content_disposition_type="inline",
    )


def _optional(value: Any) -> Any | None:
    return value if value not in (None, "") else None


@app.websocket("/ws")
async def codex_websocket(websocket: WebSocket) -> None:
    await websocket.accept()
    send_lock = asyncio.Lock()
    websocket_open = True
    thread_id: str | None = None
    thread_cwd: Path | None = None
    active_turn_id: str | None = None

    async def send(payload: dict[str, Any]) -> None:
        nonlocal websocket_open
        if not websocket_open:
            return
        async with send_lock:
            try:
                await websocket.send_json(payload)
            except (RuntimeError, WebSocketDisconnect):
                # 浏览器关闭或刷新时，标准输出读取任务可能仍会收到最后一个 Codex 事件。
                # 将其视为正常断开，并由当前端点清理子进程。
                websocket_open = False

    deletion_manager.subscribe(send)

    async def on_codex_event(event: dict[str, Any]) -> None:
        nonlocal active_turn_id
        method = event.get("method")
        if method == "turn/started":
            active_turn_id = event.get("params", {}).get("turn", {}).get("id")
        elif method == "turn/completed":
            active_turn_id = None
        await send({"type": "codex_event", "event": event})

    async def list_threads(
        workdir: str,
        *,
        cursor: str | None = None,
        search_term: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "limit": 30,
            "sortKey": "updated_at",
            "sortDirection": "desc",
            "cwd": workdir,
            # sourceKinds 省略或为空时只包含 CLI 和 VS Code；这里也要包含本演示
            # 自己持久化的 App Server 会话。
            "sourceKinds": ["cli", "vscode", "appServer"],
            "archived": False,
        }
        if cursor:
            params["cursor"] = cursor
        if search_term:
            params["searchTerm"] = search_term
        return await codex.request("thread/list", params, timeout=30)

    async def validate_thread_workdir(requested_thread_id: str, workdir: Path) -> None:
        stored = await codex.request(
            "thread/read",
            {"threadId": requested_thread_id, "includeTurns": False},
            timeout=30,
        )
        stored_cwd = stored.get("thread", {}).get("cwd")
        if not stored_cwd:
            raise ValueError("无法确认会话所属的工作目录")
        resolved_stored_cwd = settings.resolve_workdir(str(stored_cwd))
        if resolved_stored_cwd != workdir:
            raise ValueError("只能管理当前工作目录中的会话")

    async def unsubscribe_thread(loaded_thread_id: str | None) -> None:
        """释放当前连接的写入订阅，同时保留切换会话时的真实错误。"""
        if not loaded_thread_id:
            return
        with contextlib.suppress(CodexProtocolError, TimeoutError):
            await codex.request(
                "thread/unsubscribe",
                {"threadId": loaded_thread_id},
                timeout=15,
            )

    codex = CodexAppServer(settings.codex_bin, settings.default_cwd, on_codex_event)
    try:
        initialized = await codex.start()
        try:
            models_result = await codex.request("model/list", {"limit": 100}, timeout=15)
            models = models_result.get("data", [])
        except Exception:
            models = []
        try:
            threads_result = await list_threads(str(settings.default_cwd))
        except Exception:
            threads_result = {"data": [], "nextCursor": None}

        await send(
            {
                "type": "ready",
                "initialized": initialized,
                "defaultCwd": str(settings.default_cwd),
                "allowedRoots": [str(path) for path in settings.allowed_roots],
                "models": models,
                "threads": threads_result.get("data", []),
                "threadsNextCursor": threads_result.get("nextCursor"),
                "pendingDeletions": deletion_manager.pending_ids(settings.default_cwd),
            }
        )

        while True:
            message = await websocket.receive_json()
            message_type = message.get("type")

            try:
                if message_type == "start_thread":
                    if active_turn_id:
                        raise ValueError("请先停止当前轮次，再创建新会话")
                    workdir = settings.resolve_workdir(_optional(message.get("cwd")))
                    params: dict[str, Any] = {
                        "cwd": str(workdir),
                        "approvalPolicy": message.get("approvalPolicy", "on-request"),
                        "sandbox": message.get("sandbox", "workspace-write"),
                        "ephemeral": bool(message.get("ephemeral", False)),
                    }
                    if model := _optional(message.get("model")):
                        params["model"] = model
                    if personality := _optional(message.get("personality")):
                        params["personality"] = personality

                    previous_thread_id = thread_id
                    result = await codex.request("thread/start", params)
                    thread_id = result["thread"]["id"]
                    thread_cwd = workdir
                    if previous_thread_id != thread_id:
                        await unsubscribe_thread(previous_thread_id)
                    await send({"type": "thread_started", "threadId": thread_id, "result": result})

                elif message_type == "resume_thread":
                    if active_turn_id:
                        raise ValueError("请先停止当前轮次，再切换会话")
                    requested_thread_id = str(message.get("threadId", "")).strip()
                    if not requested_thread_id:
                        raise ValueError("threadId 不能为空")
                    if deletion_manager.is_pending(requested_thread_id):
                        raise ValueError("该会话已标记待删除，不能继续恢复")
                    workdir = settings.resolve_workdir(_optional(message.get("cwd")))
                    history = await codex.request(
                        "thread/read",
                        {"threadId": requested_thread_id, "includeTurns": True},
                        timeout=30,
                    )
                    previous_thread_id = thread_id
                    try:
                        result = await codex.request(
                            "thread/resume",
                            {"threadId": requested_thread_id, "cwd": str(workdir)},
                        )
                    except CodexProtocolError as exc:
                        if "active writer" not in str(exc).lower():
                            raise
                        # 持久化历史仍可安全读取。释放当前连接的上一会话，并让客户端以
                        # 只读模式展示写入锁尚未释放的目标会话。
                        await unsubscribe_thread(previous_thread_id)
                        thread_id = None
                        thread_cwd = None
                        active_turn_id = None
                        await send(
                            {
                                "type": "thread_opened_readonly",
                                "threadId": requested_thread_id,
                                "historyThread": history.get("thread"),
                                "reason": str(exc),
                            }
                        )
                        continue
                    thread_id = result["thread"]["id"]
                    thread_cwd = workdir
                    if previous_thread_id != thread_id:
                        await unsubscribe_thread(previous_thread_id)
                    await send(
                        {
                            "type": "thread_started",
                            "threadId": thread_id,
                            "result": result,
                            "historyThread": history.get("thread"),
                        }
                    )

                elif message_type == "list_threads":
                    workdir = settings.resolve_workdir(_optional(message.get("cwd")))
                    cursor = _optional(message.get("cursor"))
                    result = await list_threads(
                        str(workdir),
                        cursor=str(cursor) if cursor else None,
                        search_term=_optional(message.get("searchTerm")),
                    )
                    await send(
                        {
                            "type": "thread_list",
                            "threads": result.get("data", []),
                            "nextCursor": result.get("nextCursor"),
                            "append": bool(cursor),
                            "pendingDeletions": deletion_manager.pending_ids(workdir),
                        }
                    )

                elif message_type == "archive_thread":
                    requested_thread_id = str(message.get("threadId", "")).strip()
                    if not requested_thread_id:
                        raise ValueError("threadId 不能为空")
                    if deletion_manager.is_pending(requested_thread_id):
                        raise ValueError("该会话已标记待删除，不能再移入归档")
                    workdir = settings.resolve_workdir(_optional(message.get("cwd")))
                    if requested_thread_id == thread_id and active_turn_id:
                        raise ValueError("请先停止当前轮次，再管理这个会话")
                    await validate_thread_workdir(requested_thread_id, workdir)

                    # 当前 CLI 版本要求 thread/archive 的目标先由发起请求的 App Server
                    # 进程加载；历史列表来自持久化存储，通常尚未加载到当前浏览器连接中。
                    loaded_for_management = requested_thread_id != thread_id
                    if loaded_for_management:
                        await codex.request(
                            "thread/resume",
                            {"threadId": requested_thread_id, "cwd": str(workdir)},
                            timeout=30,
                        )

                    try:
                        await codex.request("thread/archive", {"threadId": requested_thread_id}, timeout=30)
                    except Exception:
                        if loaded_for_management:
                            await unsubscribe_thread(requested_thread_id)
                        raise
                    removed_active_thread = requested_thread_id == thread_id
                    if removed_active_thread:
                        thread_id = None
                        thread_cwd = None
                        active_turn_id = None

                    # 此时归档已经成功；后续 thread/list 失败不应让界面把整个操作报告为
                    # 失败，也不应让确认弹窗一直保持打开。
                    removal_payload: dict[str, Any] = {
                        "type": "thread_removed",
                        "mode": "archive",
                        "threadId": requested_thread_id,
                        "removedActiveThread": removed_active_thread,
                    }
                    try:
                        refreshed = await list_threads(str(workdir))
                    except Exception:
                        removal_payload["refreshFailed"] = True
                    else:
                        removal_payload["threads"] = refreshed.get("data", [])
                        removal_payload["nextCursor"] = refreshed.get("nextCursor")
                    await send(removal_payload)

                elif message_type == "delete_thread":
                    requested_thread_id = str(message.get("threadId", "")).strip()
                    if not requested_thread_id:
                        raise ValueError("threadId 不能为空")
                    workdir = settings.resolve_workdir(_optional(message.get("cwd")))
                    if requested_thread_id == thread_id:
                        # 刚创建的会话在首个轮次被接受时，记录文件可能仍为空。当前连接已通过
                        # allowlist 校验的创建/恢复流程获得 thread_cwd，因此可作为所属会话的
                        # 权威校验来源。
                        if thread_cwd != workdir:
                            raise ValueError("只能管理当前工作目录中的会话")
                    else:
                        await validate_thread_workdir(requested_thread_id, workdir)

                    # 释放当前连接前先持久化并广播删除意图。即使停止或取消订阅被中断，
                    # 独立工作任务也会继续安全重试。
                    await deletion_manager.enqueue(requested_thread_id, workdir)

                    if requested_thread_id == thread_id:
                        if active_turn_id:
                            interrupted_turn_id = active_turn_id
                            try:
                                await codex.request(
                                    "turn/interrupt",
                                    {"threadId": requested_thread_id, "turnId": interrupted_turn_id},
                                )
                            except CodexProtocolError as exc:
                                # turn/completed 可能与中断请求竞态到达；“没有活动轮次”
                                # 已满足安全删除的前置条件。
                                if "no active turn" not in str(exc).lower():
                                    raise
                            if active_turn_id == interrupted_turn_id:
                                active_turn_id = None
                        await codex.request(
                            "thread/unsubscribe",
                            {"threadId": requested_thread_id},
                            timeout=15,
                        )
                        # 取消订阅后，进程内仍有短暂的卸载宽限期。在此期间同一 App Server
                        # 仍可直接完成删除；若会话已经卸载，则由持久化工作任务稍后恢复并完成。
                        try:
                            await codex.request(
                                "thread/delete",
                                {"threadId": requested_thread_id},
                                timeout=30,
                            )
                        except (CodexProtocolError, TimeoutError):
                            pass
                        else:
                            await deletion_manager.complete(
                                requested_thread_id,
                                removed_active_thread=True,
                            )
                        thread_id = None
                        thread_cwd = None
                        active_turn_id = None

                elif message_type == "prompt":
                    if not thread_id:
                        raise ValueError("请先创建会话")
                    text = str(message.get("text", "")).strip()
                    attachments = message.get("attachments") or []
                    if not isinstance(attachments, list):
                        raise ValueError("attachments 必须是数组")
                    params = {
                        "threadId": thread_id,
                        "input": build_turn_inputs(text, attachments, thread_cwd or settings.default_cwd),
                    }
                    if effort := _optional(message.get("effort")):
                        params["effort"] = effort
                    result = await codex.request("turn/start", params)
                    active_turn_id = result["turn"]["id"]
                    await send({"type": "turn_accepted", "turnId": active_turn_id, "result": result})

                elif message_type == "interrupt":
                    if not thread_id or not active_turn_id:
                        # 重复或延迟的停止操作按成功处理：turn/completed 通知可能已经清除
                        # 活动 ID，但浏览器仍短暂显示停止按钮。
                        await send({"type": "turn_interrupted", "alreadyStopped": True})
                        continue
                    interrupted_turn_id = active_turn_id
                    result = await codex.request(
                        "turn/interrupt",
                        {"threadId": thread_id, "turnId": interrupted_turn_id},
                    )
                    if active_turn_id == interrupted_turn_id:
                        active_turn_id = None
                    await send(
                        {
                            "type": "turn_interrupted",
                            "turnId": interrupted_turn_id,
                            "result": result,
                        }
                    )

                elif message_type == "approval_response":
                    request_id = message.get("requestId")
                    if request_id is None:
                        raise ValueError("requestId 不能为空")
                    decision = message.get("decision", "decline")
                    if decision not in {"accept", "acceptForSession", "decline", "cancel"}:
                        raise ValueError("不支持的审批决定")
                    if message.get("requestMethod") == "item/permissions/requestApproval":
                        # 权限请求与命令/文件审批使用不同的响应结构。空权限配置表示拒绝
                        # 额外权限，同时允许当前轮次继续执行。
                        granted = message.get("requestedPermissions") if decision.startswith("accept") else {}
                        await codex.respond(
                            request_id,
                            {
                                "permissions": granted or {},
                                "scope": "session" if decision == "acceptForSession" else "turn",
                            },
                        )
                    else:
                        await codex.respond(request_id, {"decision": decision})
                    await send({"type": "approval_sent", "requestId": request_id, "decision": decision})

                elif message_type == "ping":
                    await send({"type": "pong"})

                else:
                    raise ValueError(f"不支持的消息类型: {message_type}")

            except CodexProtocolError as exc:
                await send(
                    {
                        "type": "error",
                        "message": str(exc),
                        "details": exc.error,
                        "requestType": message_type,
                    }
                )
            except TimeoutError:
                await send(
                    {
                        "type": "error",
                        "message": "Codex 请求超时，请稍后重试",
                        "requestType": message_type,
                    }
                )
            except (KeyError, TypeError, ValueError) as exc:
                await send({"type": "error", "message": str(exc), "requestType": message_type})

    except WebSocketDisconnect:
        websocket_open = False
    except FileNotFoundError:
        with contextlib.suppress(RuntimeError, WebSocketDisconnect):
            await send(
                {
                    "type": "fatal_error",
                    "message": f"找不到 Codex CLI: {settings.codex_bin}。请安装 Codex CLI 或设置 CODEX_BIN。",
                }
            )
    except Exception as exc:
        with contextlib.suppress(RuntimeError, WebSocketDisconnect):
            await send({"type": "fatal_error", "message": str(exc)})
    finally:
        deletion_manager.unsubscribe(send)
        await codex.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.getenv("PORT", "8000")), reload=True)
