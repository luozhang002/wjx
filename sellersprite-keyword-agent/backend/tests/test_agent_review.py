from pathlib import Path
from types import SimpleNamespace
from typing import Any

import app.agent as agent_module
from app.agent import KeywordAgentRunner, RunRecord
from app.models import RunRequest


class FakeCodexAppServer:
    output = ""
    emit_tool_call = False
    requests: list[tuple[str, dict[str, Any]]] = []
    responses: list[tuple[int | str, dict[str, Any]]] = []

    def __init__(self, _binary: str, _cwd: Path, on_event: Any):
        self.on_event = on_event

    async def start(self) -> dict[str, Any]:
        return {}

    async def request(
        self,
        method: str,
        params: dict[str, Any],
        *,
        timeout: float,
    ) -> dict[str, Any]:
        self.requests.append((method, params))
        if method == "thread/resume":
            return {"thread": {"id": params["threadId"]}}
        if method == "turn/start":
            await self.on_event(
                {"method": "turn/started", "params": {"turn": {"id": "turn-review"}}}
            )
            if self.emit_tool_call:
                await self.on_event(
                    {
                        "method": "item/tool/call",
                        "id": 99,
                        "params": {"tool": "seller_sprite_reverse_keywords", "arguments": {}},
                    }
                )
            await self.on_event(
                {"method": "item/agentMessage/delta", "params": {"delta": self.output}}
            )
            await self.on_event(
                {
                    "method": "turn/completed",
                    "params": {"turn": {"id": "turn-review", "status": "completed"}},
                }
            )
            return {"turn": {"id": "turn-review"}}
        raise AssertionError(f"未预期的请求：{method}")

    async def respond(self, request_id: int | str, result: dict[str, Any]) -> None:
        self.responses.append((request_id, result))

    async def close(self) -> None:
        return None


def make_runner(tmp_path: Path) -> KeywordAgentRunner:
    settings = SimpleNamespace(codex_bin="codex", output_dir=tmp_path)
    return KeywordAgentRunner(settings, object())  # type: ignore[arg-type]


def make_record(tmp_path: Path) -> RunRecord:
    directory = tmp_path / "B07Z82895W-review"
    directory.mkdir()
    return RunRecord(
        id="run-review",
        request=RunRequest(asin="B07Z82895W"),
        status="awaiting_review",
        thread_id="thread-review",
        analysis="第一版分析",
        artifacts={"directory": directory.name},
    )


async def test_approved_review_resumes_same_thread_and_completes(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    FakeCodexAppServer.output = "确认后的广告执行方案"
    FakeCodexAppServer.emit_tool_call = True
    FakeCodexAppServer.requests = []
    FakeCodexAppServer.responses = []
    monkeypatch.setattr(agent_module, "CodexAppServer", FakeCodexAppServer)
    record = make_record(tmp_path)
    review = record.add_review("approve", "首周控制预算")

    await make_runner(tmp_path).apply_review(record, review)

    assert record.status == "completed"
    assert record.continuation == "确认后的广告执行方案"
    resume = next(params for method, params in FakeCodexAppServer.requests if method == "thread/resume")
    assert resume == {"threadId": "thread-review"}
    assert FakeCodexAppServer.responses[0][1]["success"] is False
    assert (tmp_path / record.artifacts["directory"] / "reviewed-report.md").exists()


async def test_revision_replaces_analysis_and_waits_for_review_again(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    FakeCodexAppServer.output = "采纳人工意见后的第二版分析"
    FakeCodexAppServer.emit_tool_call = False
    FakeCodexAppServer.requests = []
    FakeCodexAppServer.responses = []
    monkeypatch.setattr(agent_module, "CodexAppServer", FakeCodexAppServer)
    record = make_record(tmp_path)
    review = record.add_review("revise", "补充长尾词风险")

    await make_runner(tmp_path).apply_review(record, review)

    assert record.status == "awaiting_review"
    assert record.analysis == "采纳人工意见后的第二版分析"
    assert record.analysis_versions == ["第一版分析"]
    assert record.revision_draft == ""
    history_path = tmp_path / record.artifacts["directory"] / "human-reviews.json"
    assert history_path.exists()
