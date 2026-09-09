from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from ..config import Settings, settings
from ..domain.schemas import (
    ConnectorStatusRead,
    SellerSpriteCollectRead,
    SellerSpriteCollectRequest,
)

_ABA_ASSISTANT_KEYWORD_FIELDS = (
    "keyword",
    "translation",
    "weekly_searches",
    "current_rank",
    "rank_1w_ago",
    "rank_4w_ago",
    "rank_12w_ago",
    "rank_change_1w",
    "rank_change_4w",
    "rank_change_12w",
    "impressions",
    "clicks",
    "ppc_low",
    "ppc_mid",
    "ppc_high",
    "spr",
    "title_density",
    "top_product_shares",
    "top_brands",
    "category_summary",
    "click_total_share_pct",
    "conversion_total_share_pct",
)
_ABA_ASSISTANT_PRODUCT_FIELDS = (
    "position",
    "asin",
    "image_url",
    "amazon_url",
    "title",
    "brand",
    "price",
    "rating",
    "review_count",
    "review_rate_pct",
    "units_sold_30d",
    "click_share_pct",
    "conversion_share_pct",
)
_ABA_ASSISTANT_PRODUCT_KEYWORD_LIMIT = 6


def compact_aba_data_for_assistant(data: dict[str, Any]) -> dict[str, Any]:
    """保留分析字段，同时限制高体积商品详情，避免 Codex 工具结果被截断。"""
    keywords = data.get("keywords")
    if not isinstance(keywords, list):
        return data
    compact_keywords: list[dict[str, Any]] = []
    product_keyword_count = 0
    for index, raw_keyword in enumerate(keywords[:50]):
        if not isinstance(raw_keyword, dict):
            continue
        keyword = {
            key: raw_keyword[key]
            for key in _ABA_ASSISTANT_KEYWORD_FIELDS
            if key in raw_keyword and raw_keyword[key] is not None
        }
        raw_products = raw_keyword.get("top_products")
        if index < _ABA_ASSISTANT_PRODUCT_KEYWORD_LIMIT and isinstance(raw_products, list):
            products = [
                {
                    key: raw_product[key]
                    for key in _ABA_ASSISTANT_PRODUCT_FIELDS
                    if key in raw_product and raw_product[key] is not None
                }
                for raw_product in raw_products[:3]
                if isinstance(raw_product, dict)
            ]
            if products:
                keyword["top_products"] = products
                product_keyword_count += 1
        compact_keywords.append(keyword)
    product_coverage = data.get("product_coverage")
    compact_coverage = (
        {
            **product_coverage,
            "assistant_keywords_with_products": product_keyword_count,
        }
        if isinstance(product_coverage, dict)
        else {"assistant_keywords_with_products": product_keyword_count}
    )
    return {**data, "product_coverage": compact_coverage, "keywords": compact_keywords}


def build_sellersprite_status(
    health: dict[str, Any],
    browser: dict[str, Any],
    current: Settings = settings,
) -> ConnectorStatusRead:
    checked_at = datetime.now(UTC)
    connected = bool(browser.get("connected") or health.get("browserBridgeConnected"))
    authenticated = bool(browser.get("authenticated"))
    mode = str(browser.get("mode") or health.get("browserMode") or "unknown")
    if connected and authenticated:
        status = "ready"
        detail = "卖家精灵页面已登录，可以开始采集 ASIN 关键词"
    elif connected:
        status = "partial"
        detail = "Chrome 扩展已连接，点击采集后打开卖家精灵并确认登录"
    else:
        status = "partial"
        detail = "采集服务在线，但 Chrome 扩展尚未连接"
    return ConnectorStatusRead(
        key="sellersprite",
        label="卖家精灵采集",
        configured=True,
        reachable=True,
        status=status,
        detail=detail,
        action_label="采集数据",
        checked_at=checked_at,
        metadata={
            "agent_running": True,
            "browser_mode": mode,
            "browser_connected": connected,
            "browser_authenticated": authenticated,
            "ui_url": current.sellersprite_ui_url,
            "max_keywords": health.get("maxKeywords"),
        },
    )


def probe_sellersprite(current: Settings = settings) -> ConnectorStatusRead:
    checked_at = datetime.now(UTC)
    try:
        with httpx.Client(base_url=current.sellersprite_agent_url, timeout=8) as client:
            health_response = client.get("/api/health")
            health_response.raise_for_status()
            browser_response = client.get("/api/browser/status")
            browser_response.raise_for_status()
            health = health_response.json()
            browser = browser_response.json()
    except (httpx.HTTPError, ValueError):
        return ConnectorStatusRead(
            key="sellersprite",
            label="卖家精灵采集",
            configured=True,
            reachable=False,
            status="partial",
            detail="卖家精灵采集服务未启动",
            action_label="检测服务",
            checked_at=checked_at,
            metadata={"agent_running": False, "ui_url": current.sellersprite_ui_url},
            error="请先在 sellersprite-keyword-agent 运行 make dev",
        )
    if not isinstance(health, dict) or not isinstance(browser, dict):
        return ConnectorStatusRead(
            key="sellersprite",
            label="卖家精灵采集",
            configured=True,
            reachable=False,
            status="partial",
            detail="卖家精灵采集服务返回格式异常",
            action_label="检测服务",
            checked_at=checked_at,
            metadata={"agent_running": True, "ui_url": current.sellersprite_ui_url},
            error="采集服务返回格式异常",
        )
    return build_sellersprite_status(health, browser, current)


def start_sellersprite_collection(
    request: SellerSpriteCollectRequest,
    current: Settings = settings,
) -> SellerSpriteCollectRead:
    with httpx.Client(base_url=current.sellersprite_agent_url, timeout=15) as client:
        try:
            browser_response = client.get("/api/browser/status")
            browser_response.raise_for_status()
            browser = browser_response.json()
            if not isinstance(browser, dict):
                raise ValueError
            if not browser.get("authenticated"):
                open_response = client.post("/api/browser/open")
                open_response.raise_for_status()
                return SellerSpriteCollectRead(
                    accepted=False,
                    requires_login=True,
                    asin=request.asin,
                    message="已打开卖家精灵，请确认登录后再次点击“采集数据”",
                    ui_url=current.sellersprite_ui_url,
                )
            run_response = client.post(
                "/api/runs",
                json={
                    "asin": request.asin,
                    "marketplace": "US",
                    "filter_preset": request.filter_preset,
                    "max_keywords": request.max_keywords,
                },
            )
            run_response.raise_for_status()
            run = run_response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise RuntimeError("卖家精灵采集任务启动失败") from exc
    run_id = str(run.get("id") or "") if isinstance(run, dict) else ""
    return SellerSpriteCollectRead(
        accepted=True,
        requires_login=False,
        asin=request.asin,
        run_id=run_id or None,
        message=f"{request.asin} 采集任务已启动，可在卖家精灵 Agent 查看进度",
        ui_url=current.sellersprite_ui_url,
    )


def collect_sellersprite_keywords_for_assistant(
    asin: str,
    *,
    max_keywords: int = 30,
    current: Settings = settings,
) -> dict[str, Any]:
    """调用采集 Agent 的纯数据接口，不启动嵌套的 Codex 分析。"""
    with httpx.Client(base_url=current.sellersprite_agent_url, timeout=240) as client:
        try:
            browser_response = client.get("/api/browser/status")
            browser_response.raise_for_status()
            browser = browser_response.json()
            if not isinstance(browser, dict):
                raise ValueError
            if not browser.get("authenticated"):
                open_response = client.post("/api/browser/open")
                open_response.raise_for_status()
                browser = open_response.json()
                if not isinstance(browser, dict) or not browser.get("authenticated"):
                    return {
                        "success": False,
                        "requires_login": True,
                        "message": "已打开卖家精灵，请确认登录后再次提问。",
                        "ui_url": current.sellersprite_ui_url,
                    }
            collection_response = client.post(
                "/api/collections/preview",
                json={
                    "asin": asin,
                    "marketplace": "US",
                    "filter_preset": "all",
                    "max_keywords": min(max(max_keywords, 1), 50),
                },
            )
            collection_response.raise_for_status()
            collection = collection_response.json()
            if not isinstance(collection, dict):
                raise ValueError
            data = collection.get("data")
            if not isinstance(data, dict):
                raise ValueError
            keywords = data.get("keywords")
            if isinstance(keywords, list):
                data = {**data, "keywords": keywords[:50]}
            return {"success": True, "status": collection.get("status"), "data": data}
        except httpx.HTTPStatusError as exc:
            detail = ""
            try:
                body = exc.response.json()
                if isinstance(body, dict):
                    detail = str(body.get("detail") or "")
            except ValueError:
                detail = ""
            return {
                "success": False,
                "requires_login": exc.response.status_code == 409,
                "message": (detail or "卖家精灵数据读取失败")[:300],
                "ui_url": current.sellersprite_ui_url,
            }
        except (httpx.HTTPError, ValueError):
            return {
                "success": False,
                "requires_login": False,
                "message": "卖家精灵数据读取失败，请检查采集 Agent 与浏览器扩展。",
                "ui_url": current.sellersprite_ui_url,
            }


def collect_sellersprite_keyword_miner_for_assistant(
    keyword: str,
    *,
    max_keywords: int = 50,
    current: Settings = settings,
) -> dict[str, Any]:
    """读取卖家精灵关键词挖掘结果，不启动嵌套的 Codex 分析。"""
    with httpx.Client(base_url=current.sellersprite_agent_url, timeout=240) as client:
        try:
            browser_response = client.get("/api/browser/status")
            browser_response.raise_for_status()
            browser = browser_response.json()
            if not isinstance(browser, dict):
                raise ValueError
            if not browser.get("authenticated"):
                open_response = client.post("/api/browser/open")
                open_response.raise_for_status()
                browser = open_response.json()
                if not isinstance(browser, dict) or not browser.get("authenticated"):
                    return {
                        "success": False,
                        "requires_login": True,
                        "message": "已打开卖家精灵，请确认登录后再次提问。",
                        "ui_url": current.sellersprite_ui_url,
                    }
            collection_response = client.post(
                "/api/keyword-miner/preview",
                json={
                    "keyword": keyword,
                    "marketplace": "US",
                    "max_keywords": min(max(max_keywords, 1), 50),
                },
            )
            collection_response.raise_for_status()
            collection = collection_response.json()
            if not isinstance(collection, dict):
                raise ValueError
            data = collection.get("data")
            if not isinstance(data, dict):
                raise ValueError
            keywords = data.get("keywords")
            if isinstance(keywords, list):
                data = {**data, "keywords": keywords[:50]}
            return {"success": True, "status": collection.get("status"), "data": data}
        except httpx.HTTPStatusError as exc:
            detail = ""
            try:
                body = exc.response.json()
                if isinstance(body, dict):
                    detail = str(body.get("detail") or "")
            except ValueError:
                detail = ""
            return {
                "success": False,
                "requires_login": exc.response.status_code == 409,
                "message": (detail or "卖家精灵关键词挖掘失败")[:300],
                "ui_url": current.sellersprite_ui_url,
            }
        except (httpx.HTTPError, ValueError):
            return {
                "success": False,
                "requires_login": False,
                "message": "卖家精灵关键词挖掘失败，请检查采集 Agent 与浏览器扩展。",
                "ui_url": current.sellersprite_ui_url,
            }


def collect_sellersprite_aba_for_assistant(
    query: str,
    *,
    query_type: str,
    max_keywords: int = 50,
    current: Settings = settings,
) -> dict[str, Any]:
    """读取卖家精灵 ABA 数据选品结果，不启动嵌套的 Codex 分析。"""
    with httpx.Client(base_url=current.sellersprite_agent_url, timeout=240) as client:
        try:
            browser_response = client.get("/api/browser/status")
            browser_response.raise_for_status()
            browser = browser_response.json()
            if not isinstance(browser, dict):
                raise ValueError
            if not browser.get("authenticated"):
                open_response = client.post("/api/browser/open")
                open_response.raise_for_status()
                browser = open_response.json()
                if not isinstance(browser, dict) or not browser.get("authenticated"):
                    return {
                        "success": False,
                        "requires_login": True,
                        "message": "已打开卖家精灵，请确认登录后再次提问。",
                        "ui_url": current.sellersprite_ui_url,
                    }
            collection_response = client.post(
                "/api/aba-research/preview",
                json={
                    "query": query,
                    "query_type": query_type,
                    "marketplace": "US",
                    "max_keywords": min(max(max_keywords, 1), 50),
                },
            )
            collection_response.raise_for_status()
            collection = collection_response.json()
            if not isinstance(collection, dict):
                raise ValueError
            data = collection.get("data")
            if not isinstance(data, dict):
                raise ValueError
            data = compact_aba_data_for_assistant(data)
            return {"success": True, "status": collection.get("status"), "data": data}
        except httpx.HTTPStatusError as exc:
            detail = ""
            try:
                body = exc.response.json()
                if isinstance(body, dict):
                    detail = str(body.get("detail") or "")
            except ValueError:
                detail = ""
            return {
                "success": False,
                "requires_login": exc.response.status_code == 409,
                "message": (detail or "卖家精灵 ABA 数据选品失败")[:300],
                "ui_url": current.sellersprite_ui_url,
            }
        except (httpx.HTTPError, ValueError):
            return {
                "success": False,
                "requires_login": False,
                "message": "卖家精灵 ABA 数据选品失败，请检查采集 Agent 与浏览器扩展。",
                "ui_url": current.sellersprite_ui_url,
            }
