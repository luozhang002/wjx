from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .browser import BrowserAdapter
from .codex_client import CodexAppServer
from .config import Settings
from .models import RunRequest
from .reports import write_artifacts, write_human_review_artifacts


TOOL_NAME = "seller_sprite_reverse_keywords"
TOOL_SPEC = {
    "type": "function",
    "name": TOOL_NAME,
    "description": (
        "在已登录的卖家精灵关键词反查页输入一个 Amazon US ASIN，"
        "读取关键词、流量、排名、搜索量、购买量和 PPC 指标。"
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "asin": {"type": "string", "description": "10 位 Amazon ASIN"},
            "filter_preset": {
                "type": "string",
                "enum": ["all", "primary", "long_tail"],
            },
            "max_keywords": {"type": "integer", "minimum": 1, "maximum": 200},
        },
        "required": ["asin", "filter_preset", "max_keywords"],
        "additionalProperties": False,
    },
}


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(slots=True)
class RunRecord:
    id: str
    request: RunRequest
    status: str = "queued"
    message: str = "任务已进入队列"
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)
    thread_id: str | None = None
    turn_id: str | None = None
    analysis: str = ""
    continuation: str = ""
    revision_draft: str = ""
    analysis_versions: list[str] = field(default_factory=list)
    reviews: list[dict[str, Any]] = field(default_factory=list)
    tool_result: dict[str, Any] | None = None
    artifacts: dict[str, str] | None = None
    error: str | None = None
    events: list[dict[str, str]] = field(default_factory=list)

    def update(self, status: str, message: str) -> None:
        self.status = status
        self.message = message
        self.updated_at = now_iso()
        self.events.append({"at": self.updated_at, "status": status, "message": message})

    def add_review(self, action: str, comment: str) -> dict[str, Any]:
        review = {
            "id": uuid.uuid4().hex[:12],
            "round": len(self.reviews) + 1,
            "action": action,
            "comment": comment,
            "created_at": now_iso(),
        }
        self.reviews.append(review)
        self.updated_at = review["created_at"]
        return review

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "request": self.request.model_dump(),
            "status": self.status,
            "message": self.message,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "thread_id": self.thread_id,
            "turn_id": self.turn_id,
            "analysis": self.analysis,
            "continuation": self.continuation,
            "revision_draft": self.revision_draft,
            "analysis_versions": self.analysis_versions,
            "reviews": self.reviews,
            "tool_result": self.tool_result,
            "artifacts": self.artifacts,
            "error": self.error,
            "events": self.events,
        }


class RunStore:
    def __init__(self) -> None:
        self.records: dict[str, RunRecord] = {}
        self.tasks: dict[str, asyncio.Task[None]] = {}

    def create(self, request: RunRequest) -> RunRecord:
        record = RunRecord(id=uuid.uuid4().hex[:12], request=request)
        record.events.append(
            {"at": record.created_at, "status": record.status, "message": record.message}
        )
        self.records[record.id] = record
        return record

    def get(self, run_id: str) -> RunRecord | None:
        return self.records.get(run_id)

    def attach(self, run_id: str, task: asyncio.Task[None]) -> None:
        self.tasks[run_id] = task
        task.add_done_callback(lambda _: self.tasks.pop(run_id, None))

    def is_active(self, run_id: str) -> bool:
        task = self.tasks.get(run_id)
        return bool(task and not task.done())


class KeywordAgentRunner:
    def __init__(self, settings: Settings, browser: BrowserAdapter):
        self.settings = settings
        self.browser = browser

    async def run(self, record: RunRecord) -> None:
        completed = asyncio.Event()
        client: CodexAppServer | None = None

        async def on_event(event: dict[str, Any]) -> None:
            method = event.get("method")
            params = event.get("params") or {}
            if method == "thread/started" and not record.thread_id:
                record.thread_id = (params.get("thread") or {}).get("id")
            elif method == "turn/started":
                record.turn_id = (params.get("turn") or {}).get("id")
                record.update("agent_running", "Codex 已开始规划关键词调研")
            elif method == "item/agentMessage/delta":
                record.analysis += str(params.get("delta") or "")
                record.updated_at = now_iso()
            elif method == "item/tool/call":
                if client is None:
                    raise RuntimeError("Codex 客户端尚未初始化")
                await self._handle_tool_call(client, event, record)
            elif method == "turn/completed":
                turn = params.get("turn") or {}
                status = turn.get("status")
                if status == "failed":
                    record.error = str(turn.get("error") or "Codex 分析失败")
                completed.set()

        try:
            record.update("starting_agent", "正在启动 Codex App Server")
            client = CodexAppServer(self.settings.codex_bin, Path(__file__).resolve().parents[2], on_event)
            await client.start()
            thread = await client.request(
                "thread/start",
                {
                    "cwd": str(Path(__file__).resolve().parents[2]),
                    "sandbox": "read-only",
                    "approvalPolicy": "never",
                    "ephemeral": False,
                    "dynamicTools": [TOOL_SPEC],
                    "developerInstructions": (
                        "你是 Amazon 关键词研究代理。必须先且仅调用一次 "
                        f"{TOOL_NAME}，严格使用用户给出的 ASIN、筛选类型和条数。"
                        "工具返回后用中文给出简洁、可执行的关键词与广告建议；"
                        "明确区分页面事实和你的推断，覆盖不完整时必须说明，不能编造缺失指标。"
                        "创建线程后的第一轮只完成待审核分析，不执行后续落地；客户端会收集"
                        "人工意见并在同一线程发起后续轮次，后续轮次应按人工的同意或修订要求执行。"
                    ),
                },
                timeout=30,
            )
            record.thread_id = thread["thread"]["id"]
            prompt = (
                f"调研 Amazon US ASIN {record.request.asin}。"
                f"筛选类型为 {record.request.filter_preset}，最多提取 "
                f"{record.request.max_keywords} 个关键词。请调用工具后分析："
                "核心大词、高意向长尾词、自然排名与广告排名机会、PPC 建议及数据局限。"
            )
            turn = await client.request(
                "turn/start",
                {
                    "threadId": record.thread_id,
                    "input": [{"type": "text", "text": prompt}],
                    "effort": "medium",
                },
                timeout=30,
            )
            record.turn_id = turn["turn"]["id"]
            await asyncio.wait_for(completed.wait(), timeout=300)
            if record.error:
                raise RuntimeError(record.error)
            if record.tool_result is None:
                raise RuntimeError("Codex 没有调用卖家精灵动态工具")
            if not record.analysis.strip():
                raise RuntimeError("Codex 没有返回可供人工审核的分析")
            await client.close()
            client = None
            record.update("awaiting_review", "关键词分析已完成，等待人工确认")
        except Exception as exc:
            record.error = str(exc)
            record.update("failed", f"任务失败：{exc}")
        finally:
            if client:
                await client.close()

    async def apply_review(self, record: RunRecord, review: dict[str, Any]) -> None:
        """在持久化 Codex 线程上追加人工意见，并执行修订或确认后的下一阶段。"""
        is_revision = review["action"] == "revise"
        completed = asyncio.Event()
        client: CodexAppServer | None = None

        async def on_event(event: dict[str, Any]) -> None:
            method = event.get("method")
            params = event.get("params") or {}
            if method == "turn/started":
                record.turn_id = (params.get("turn") or {}).get("id")
            elif method == "item/agentMessage/delta":
                delta = str(params.get("delta") or "")
                if is_revision:
                    record.revision_draft += delta
                else:
                    record.continuation += delta
                record.updated_at = now_iso()
            elif method == "item/tool/call":
                if client is None:
                    raise RuntimeError("Codex 客户端尚未初始化")
                request_id = event.get("id")
                if request_id is not None:
                    await client.respond(
                        request_id,
                        {
                            "contentItems": [
                                {
                                    "type": "inputText",
                                    "text": "人工审核阶段不允许重新抓取数据，请使用线程中已有结果。",
                                }
                            ],
                            "success": False,
                        },
                    )
            elif method == "turn/completed":
                turn = params.get("turn") or {}
                if turn.get("status") == "failed":
                    record.error = str(turn.get("error") or "Codex 后续执行失败")
                completed.set()

        try:
            if not record.thread_id:
                raise RuntimeError("任务缺少可恢复的 Codex 线程 ID")
            record.error = None
            if is_revision:
                record.revision_draft = ""
                record.update("revision_running", "Codex 正在根据人工意见修订分析")
            else:
                record.continuation = ""
                record.update("continuing", "人工已确认，Codex 正在执行后续流程")

            if record.artifacts:
                write_human_review_artifacts(
                    record.artifacts,
                    self.settings.output_dir,
                    asin=record.request.asin,
                    analysis=record.analysis,
                    continuation="",
                    reviews=record.reviews,
                )

            client = CodexAppServer(
                self.settings.codex_bin,
                Path(__file__).resolve().parents[2],
                on_event,
            )
            await client.start()
            await client.request(
                "thread/resume",
                {"threadId": record.thread_id},
                timeout=30,
            )
            prompt = self._review_prompt(record, review)
            turn = await client.request(
                "turn/start",
                {
                    "threadId": record.thread_id,
                    "input": [{"type": "text", "text": prompt}],
                    "effort": "medium",
                },
                timeout=30,
            )
            record.turn_id = turn["turn"]["id"]
            await asyncio.wait_for(completed.wait(), timeout=300)
            if record.error:
                raise RuntimeError(record.error)

            if is_revision:
                revised = record.revision_draft.strip()
                if not revised:
                    raise RuntimeError("Codex 没有返回修订后的分析")
                record.analysis_versions.append(record.analysis)
                record.analysis = revised
                record.revision_draft = ""
                if record.artifacts:
                    write_human_review_artifacts(
                        record.artifacts,
                        self.settings.output_dir,
                        asin=record.request.asin,
                        analysis=record.analysis,
                        continuation="",
                        reviews=record.reviews,
                    )
                await client.close()
                client = None
                record.update("awaiting_review", "分析已按人工意见修订，等待再次确认")
                return

            if not record.continuation.strip():
                raise RuntimeError("Codex 没有返回确认后的后续执行方案")
            if record.artifacts:
                write_human_review_artifacts(
                    record.artifacts,
                    self.settings.output_dir,
                    asin=record.request.asin,
                    analysis=record.analysis,
                    continuation=record.continuation,
                    reviews=record.reviews,
                )
            await client.close()
            client = None
            record.update("completed", "人工确认后的 Codex 后续流程已完成")
        except Exception as exc:
            record.error = str(exc)
            record.update("failed", f"人工审核后续流程失败：{exc}")
        finally:
            if client:
                await client.close()

    @staticmethod
    def _review_prompt(record: RunRecord, review: dict[str, Any]) -> str:
        comment = review.get("comment") or "无补充意见"
        if review["action"] == "revise":
            return (
                "人工审核未通过上一轮分析。人工意见如下：\n"
                f"{comment}\n\n"
                "请基于线程中已有的卖家精灵真实数据和上述意见，重新审查并输出一份完整的"
                "替代版中文分析。不要重新调用浏览器或卖家精灵工具；明确说明采纳了哪些人工意见，"
                "继续区分页面事实与推断。输出将再次进入人工确认。"
            )
        return (
            "人工已经确认上一轮关键词分析，可以进入后续执行阶段。人工补充意见如下：\n"
            f"{comment}\n\n"
            f"请基于线程中已有的 {record.request.asin} 真实关键词数据、上一轮分析和人工意见，"
            "输出确认后的可执行中文方案。不要重新调用浏览器或卖家精灵工具。方案至少包含："
            "关键词分组与优先级、广告活动结构、匹配方式、起始竞价依据、否定词/风险项、"
            "7 天验证步骤和需要人工复核的指标；明确标注你如何落实人工意见。"
        )

    async def _handle_tool_call(
        self,
        client: CodexAppServer,
        event: dict[str, Any],
        record: RunRecord,
    ) -> None:
        params = event.get("params") or {}
        request_id = event.get("id")
        if request_id is None:
            raise RuntimeError("动态工具请求缺少 JSON-RPC id")
        if params.get("tool") != TOOL_NAME:
            await client.respond(
                request_id,
                {
                    "contentItems": [
                        {"type": "inputText", "text": f"不支持的工具：{params.get('tool')}"}
                    ],
                    "success": False,
                },
            )
            return
        arguments = params.get("arguments") or {}
        expected = record.request
        if str(arguments.get("asin", "")).upper() != expected.asin:
            arguments["asin"] = expected.asin
        arguments["filter_preset"] = expected.filter_preset
        arguments["max_keywords"] = min(
            int(arguments.get("max_keywords") or expected.max_keywords),
            expected.max_keywords,
            self.settings.max_keywords_limit,
        )
        try:
            record.update("browsing", "正在操作卖家精灵并读取关键词表")
            async def report_progress(message: str) -> None:
                record.update("browsing", message)

            data = await self.browser.scrape(
                expected.asin,
                filter_preset=arguments["filter_preset"],
                max_keywords=arguments["max_keywords"],
                on_progress=report_progress,
            )
            record.tool_result = data
            record.artifacts = write_artifacts(data, self.settings.output_dir)
            record.update("analyzing", "页面数据已提取，Codex 正在生成分析")
            await client.respond(
                request_id,
                {
                    "contentItems": [
                        {
                            "type": "inputText",
                            "text": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                        }
                    ],
                    "success": True,
                },
            )
        except Exception as exc:
            record.error = str(exc)
            await client.respond(
                request_id,
                {
                    "contentItems": [{"type": "inputText", "text": f"工具执行失败：{exc}"}],
                    "success": False,
                },
            )
            record.update("failed", f"浏览器工具失败：{exc}")
