"""验证当前 Codex CLI 的 App Server dynamicTools 请求/响应链。"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from app.agent import TOOL_NAME, TOOL_SPEC
from app.codex_client import CodexAppServer


async def main() -> None:
    done = asyncio.Event()
    tool_called = False
    answer: list[str] = []
    client: CodexAppServer | None = None

    async def on_event(event: dict[str, Any]) -> None:
        nonlocal tool_called
        method = event.get("method")
        params = event.get("params") or {}
        if method == "item/tool/call":
            assert client is not None
            assert params.get("tool") == TOOL_NAME
            tool_called = True
            await client.respond(
                event["id"],
                {
                    "contentItems": [
                        {
                            "type": "inputText",
                            "text": json.dumps(
                                {
                                    "asin": "B07Z82895W",
                                    "coverage": {"captured": 1, "reported_total": 1},
                                    "keywords": [
                                        {"keyword": "phone stand", "monthly_searches": 1000}
                                    ],
                                }
                            ),
                        }
                    ],
                    "success": True,
                },
            )
        elif method == "item/agentMessage/delta":
            answer.append(str(params.get("delta") or ""))
        elif method == "turn/completed":
            done.set()

    project_root = Path(__file__).resolve().parents[2]
    client = CodexAppServer("codex", project_root, on_event)
    try:
        await client.start()
        thread = await client.request(
            "thread/start",
            {
                "cwd": str(project_root),
                "sandbox": "read-only",
                "approvalPolicy": "never",
                "ephemeral": True,
                "dynamicTools": [TOOL_SPEC],
                "developerInstructions": f"必须调用一次 {TOOL_NAME}，然后只回复 DYNAMIC_TOOL_OK。",
            },
        )
        await client.request(
            "turn/start",
            {
                "threadId": thread["thread"]["id"],
                "input": [
                    {
                        "type": "text",
                        "text": "查询 B07Z82895W，filter_preset=all，max_keywords=1。",
                    }
                ],
            },
        )
        await asyncio.wait_for(done.wait(), timeout=120)
    finally:
        await client.close()

    rendered = "".join(answer)
    if not tool_called or "DYNAMIC_TOOL_OK" not in rendered:
        raise RuntimeError(f"动态工具 smoke test 失败：tool_called={tool_called}, answer={rendered!r}")
    print("DYNAMIC_TOOL_OK")


if __name__ == "__main__":
    asyncio.run(main())
