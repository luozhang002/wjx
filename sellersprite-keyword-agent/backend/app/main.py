from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .agent import KeywordAgentRunner, RunStore
from .browser import BrowserAdapter, SellerSpriteBrowser
from .browser_bridge import ChromeExtensionBridge
from .config import Settings
from .extension_browser import ChromeExtensionSellerSpriteBrowser
from .models import (
    AbaResearchRequest,
    BrowserStatus,
    HumanReviewRequest,
    KeywordMinerRequest,
    RunRequest,
)


settings = Settings.load()
settings.output_dir.mkdir(parents=True, exist_ok=True)
bridge = ChromeExtensionBridge(settings.bridge_token_path)
browser: BrowserAdapter
if settings.browser_mode == "extension":
    browser = ChromeExtensionSellerSpriteBrowser(bridge)
else:
    browser = SellerSpriteBrowser(settings)
runs = RunStore()
runner = KeywordAgentRunner(settings, browser)


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await browser.close()
    await bridge.close()


app = FastAPI(title="卖家精灵关键词代理", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/artifacts", StaticFiles(directory=settings.output_dir), name="artifacts")


@app.get("/api/health")
async def health() -> dict[str, object]:
    return {
        "ok": True,
        "browserMode": browser.mode,
        "browserBridgeConnected": bridge.connected,
        "dynamicTools": True,
        "maxKeywords": settings.max_keywords_limit,
    }


@app.get("/api/browser/bridge-config")
async def browser_bridge_config() -> JSONResponse:
    response = JSONResponse(
        {
            "mode": settings.browser_mode,
            "connected": bridge.connected,
            "websocketUrl": "ws://127.0.0.1:8001/ws/browser-bridge",
            "token": bridge.token,
            "extensionDirectory": str(settings.extension_dir),
        }
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@app.websocket("/ws/browser-bridge")
async def browser_bridge_socket(websocket: WebSocket) -> None:
    origin = websocket.headers.get("origin", "")
    if not origin.startswith("chrome-extension://"):
        await websocket.close(code=1008, reason="浏览器桥接认证失败")
        return
    await websocket.accept()
    authenticated = False
    try:
        authentication = await asyncio.wait_for(websocket.receive_json(), timeout=5)
        if (
            not isinstance(authentication, dict)
            or authentication.get("type") != "auth"
            or not bridge.validate_token(str(authentication.get("token") or ""))
        ):
            await websocket.close(code=1008, reason="浏览器桥接 Token 无效")
            return
        await bridge.attach(websocket)
        authenticated = True
        await bridge.handle_message(
            websocket,
            {
                "type": "hello",
                "clientId": authentication.get("clientId"),
                "version": authentication.get("version"),
                "userAgent": authentication.get("userAgent"),
            },
        )
        while True:
            message = await websocket.receive_json()
            if isinstance(message, dict):
                await bridge.handle_message(websocket, message)
    except (TimeoutError, WebSocketDisconnect):
        pass
    finally:
        if authenticated:
            await bridge.detach(websocket)


@app.get("/api/browser/status", response_model=BrowserStatus)
async def browser_status() -> dict[str, object]:
    return await browser.status()


@app.post("/api/browser/open", response_model=BrowserStatus)
async def browser_open() -> dict[str, object]:
    try:
        return await browser.open_login()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/api/collections/preview")
async def collect_preview(request: RunRequest) -> dict[str, object]:
    """只抓取并返回结构化数据，不启动 Codex 或人工审核流程。"""
    if request.max_keywords > settings.max_keywords_limit:
        raise HTTPException(
            status_code=422,
            detail=f"max_keywords 不能超过 {settings.max_keywords_limit}",
        )
    browser_state = await browser.status()
    if not browser_state.get("authenticated"):
        raise HTTPException(status_code=409, detail="卖家精灵尚未登录")

    last_error: Exception | None = None
    for attempt in range(2):
        try:
            data = await browser.scrape(
                request.asin,
                filter_preset=request.filter_preset,
                max_keywords=request.max_keywords,
            )
            return {"status": "completed", "data": data}
        except Exception as exc:
            last_error = exc
            if attempt == 0:
                await asyncio.sleep(1)
    raise HTTPException(
        status_code=503,
        detail=f"卖家精灵采集失败：{last_error}",
    )


@app.post("/api/keyword-miner/preview")
async def keyword_miner_preview(request: KeywordMinerRequest) -> dict[str, object]:
    """按种子词读取关键词挖掘页前 50 条，不启动 Codex 或人工审核流程。"""
    browser_state = await browser.status()
    if not browser_state.get("authenticated"):
        raise HTTPException(status_code=409, detail="卖家精灵尚未登录")

    try:
        data = await browser.mine(
            request.keyword,
            max_keywords=request.max_keywords,
        )
        return {"status": "completed", "data": data}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"关键词挖掘失败：{exc}") from exc


@app.post("/api/aba-research/preview")
async def aba_research_preview(request: AbaResearchRequest) -> dict[str, object]:
    """按关键词或 ASIN 读取 ABA 数据选品页前 50 条，不启动 Codex。"""
    browser_state = await browser.status()
    if not browser_state.get("authenticated"):
        raise HTTPException(status_code=409, detail="卖家精灵尚未登录")

    try:
        data = await browser.research_aba(
            request.query,
            query_type=request.query_type,
            max_keywords=request.max_keywords,
        )
        return {"status": "completed", "data": data}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"ABA 数据选品失败：{exc}") from exc


@app.post("/api/runs", status_code=202)
async def create_run(request: RunRequest) -> dict[str, object]:
    if request.max_keywords > settings.max_keywords_limit:
        raise HTTPException(
            status_code=422,
            detail=f"max_keywords 不能超过 {settings.max_keywords_limit}",
        )
    record = runs.create(request)
    task = asyncio.create_task(runner.run(record), name=f"keyword-run-{record.id}")
    runs.attach(record.id, task)
    return record.to_dict()


@app.get("/api/runs/{run_id}")
async def get_run(run_id: str) -> dict[str, object]:
    record = runs.get(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return record.to_dict()


@app.post("/api/runs/{run_id}/review", status_code=202)
async def review_run(run_id: str, review_request: HumanReviewRequest) -> dict[str, object]:
    record = runs.get(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    if runs.is_active(run_id) or record.status != "awaiting_review":
        raise HTTPException(status_code=409, detail="任务当前不接受人工确认")

    review = record.add_review(review_request.action, review_request.comment)
    if review_request.action == "approve":
        record.update("review_approved", "已记录人工确认，正在启动 Codex 后续流程")
    else:
        record.update("revision_requested", "已记录人工意见，正在启动 Codex 修订")
    task = asyncio.create_task(
        runner.apply_review(record, review),
        name=f"keyword-review-{record.id}-{review['round']}",
    )
    runs.attach(record.id, task)
    return record.to_dict()
