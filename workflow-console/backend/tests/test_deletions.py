from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest

from app.codex_client import CodexProtocolError
from app.deletions import PendingDeletionManager


class FakeCodexClient:
    def __init__(self, state: dict[str, Any], cwd: Path) -> None:
        self.state = state
        self.cwd = cwd

    async def start(self) -> dict[str, Any]:
        return {}

    async def close(self) -> None:
        self.state["closed"] = self.state.get("closed", 0) + 1

    async def request(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        timeout: float = 60,
    ) -> dict[str, Any]:
        del timeout
        params = params or {}
        if method == "thread/read":
            return {"thread": {"id": params["threadId"], "cwd": str(self.cwd)}}
        if method == "thread/resume":
            self.state["resume_calls"] = self.state.get("resume_calls", 0) + 1
            failures = self.state.get("active_writer_failures", 0)
            if failures:
                self.state["active_writer_failures"] = failures - 1
                raise CodexProtocolError({"message": "thread already has an active writer"})
            return {"thread": {"id": params["threadId"]}}
        if method == "thread/delete":
            self.state.setdefault("deleted", []).append(params["threadId"])
            return {}
        if method == "thread/unsubscribe":
            return {"status": "unsubscribed"}
        raise AssertionError(f"Unexpected method: {method}")


def manager_for(
    tmp_path: Path,
    state: dict[str, Any],
    *,
    retry_interval: float = 0.01,
) -> PendingDeletionManager:
    def resolve_workdir(requested: str | None) -> Path:
        resolved = Path(requested).resolve() if requested else tmp_path.resolve()
        if resolved != tmp_path.resolve():
            raise ValueError("outside test workspace")
        return resolved

    def client_factory(_binary: str, cwd: Path, _on_event: Any) -> FakeCodexClient:
        return FakeCodexClient(state, cwd)

    return PendingDeletionManager(
        codex_bin="codex",
        default_cwd=tmp_path,
        queue_path=tmp_path / ".codex-app-server" / "pending-deletions.json",
        resolve_workdir=resolve_workdir,
        retry_interval=retry_interval,
        client_factory=client_factory,  # type: ignore[arg-type]
    )


@pytest.mark.asyncio
async def test_active_writer_is_retried_until_safe_delete_completes(tmp_path: Path) -> None:
    state: dict[str, Any] = {"active_writer_failures": 1}
    manager = manager_for(tmp_path, state)
    events: list[dict[str, Any]] = []
    removed = asyncio.Event()

    async def listener(payload: dict[str, Any]) -> None:
        events.append(payload)
        if payload.get("type") == "thread_removed":
            removed.set()

    manager.subscribe(listener)
    await manager.start()
    try:
        await manager.enqueue("thread-1", tmp_path)
        await asyncio.wait_for(removed.wait(), timeout=1)
    finally:
        await manager.close()

    assert [event["type"] for event in events] == [
        "thread_delete_pending",
        "thread_removed",
    ]
    assert state["resume_calls"] == 2
    assert state["deleted"] == ["thread-1"]
    assert manager.pending_ids(tmp_path) == []
    assert not (tmp_path / ".codex-app-server" / "pending-deletions.json").exists()


@pytest.mark.asyncio
async def test_pending_deletion_survives_manager_restart(tmp_path: Path) -> None:
    queue_path = tmp_path / ".codex-app-server" / "pending-deletions.json"
    blocked_state: dict[str, Any] = {"active_writer_failures": 100}
    first = manager_for(tmp_path, blocked_state, retry_interval=60)
    await first.start()
    await first.enqueue("thread-2", tmp_path)
    await asyncio.sleep(0)
    await first.close()

    assert queue_path.exists()

    resumed_state: dict[str, Any] = {}
    second = manager_for(tmp_path, resumed_state)
    removed = asyncio.Event()

    async def listener(payload: dict[str, Any]) -> None:
        if payload.get("type") == "thread_removed":
            removed.set()

    second.subscribe(listener)
    await second.start()
    try:
        assert second.pending_ids(tmp_path) == ["thread-2"]
        await asyncio.wait_for(removed.wait(), timeout=1)
    finally:
        await second.close()

    assert resumed_state["deleted"] == ["thread-2"]
    assert not queue_path.exists()
