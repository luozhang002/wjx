from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

from .browser import parse_aba_research_rows, parse_keyword_miner_rows, parse_table_rows
from .browser_bridge import ChromeExtensionBridge


class ChromeExtensionSellerSpriteBrowser:
    """通过日常 Chrome 内的 Manifest V3 扩展复用现有卖家精灵登录态。"""

    mode = "extension"

    def __init__(self, bridge: ChromeExtensionBridge):
        self.bridge = bridge
        self._lock = asyncio.Lock()

    async def status(self) -> dict[str, Any]:
        if not self.bridge.connected:
            return {
                "running": False,
                "connected": False,
                "mode": self.mode,
                "authenticated": False,
                "page_url": None,
                "message": "等待日常 Chrome 扩展连接",
            }
        try:
            result = await self.bridge.request("status", timeout=8)
        except Exception as exc:
            return {
                "running": True,
                "connected": True,
                "mode": self.mode,
                "authenticated": False,
                "page_url": None,
                "message": f"Chrome 扩展已连接，但状态检查失败：{exc}",
            }
        return {
            "running": True,
            "connected": True,
            "mode": self.mode,
            "authenticated": bool(result.get("authenticated")),
            "page_url": result.get("pageUrl"),
            "message": str(result.get("message") or "日常 Chrome 扩展已连接"),
        }

    async def open_login(self) -> dict[str, Any]:
        await self.bridge.request("open", timeout=15)
        return await self.status()

    async def scrape(
        self,
        asin: str,
        *,
        filter_preset: str,
        max_keywords: int,
        on_progress: Callable[[str], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        async with self._lock:
            if on_progress:
                await on_progress("正在通过扩展连接日常 Chrome")
            result = await self.bridge.request(
                "scrape",
                {
                    "asin": asin,
                    "filterPreset": filter_preset,
                    "maxKeywords": max_keywords,
                },
                timeout=180,
            )
            raw_rows = result.get("rawRows") or []
            rows = parse_table_rows(raw_rows, filter_preset)
            seen: set[str] = set()
            unique_rows: list[dict[str, Any]] = []
            for row in rows:
                if row["keyword"] in seen:
                    continue
                seen.add(row["keyword"])
                unique_rows.append(row)
                if len(unique_rows) >= max_keywords:
                    break
            if not unique_rows:
                raise RuntimeError("Chrome 扩展没有返回可解析的关键词行")
            if on_progress:
                await on_progress(
                    f"日常 Chrome 已提取 {len(unique_rows)} 条关键词，正在交给 Codex"
                )
            product = result.get("product") or {}
            reported_total = product.get("total_results")
            return {
                "asin": asin,
                "marketplace": "US",
                "source_url": result.get("pageUrl"),
                "scraped_at": datetime.now(UTC).isoformat(),
                "filter_preset": filter_preset,
                "product": product,
                "coverage": {
                    "captured": len(unique_rows),
                    "reported_total": reported_total,
                    "pages_scraped": int(result.get("pagesScraped") or 1),
                    "complete": bool(
                        reported_total is not None and len(unique_rows) >= int(reported_total)
                    ),
                },
                "keywords": unique_rows,
                "notes": [
                    "数据来自日常 Chrome 当前卖家精灵账号可见页面。",
                    "扩展只具备 sellersprite.com 页面访问权，不读取或导出 Cookie。",
                    "当 captured 小于 reported_total 时，本次结果是按 max_keywords 截取的样本。",
                ],
            }

    async def mine(
        self,
        keyword: str,
        *,
        max_keywords: int,
        on_progress: Callable[[str], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        async with self._lock:
            if on_progress:
                await on_progress("正在通过扩展打开关键词挖掘页")
            result = await self.bridge.request(
                "mine",
                {"keyword": keyword, "maxKeywords": max_keywords},
                timeout=180,
            )
            rows = parse_keyword_miner_rows(result.get("rawRows") or [])
            seen: set[str] = set()
            unique_rows: list[dict[str, Any]] = []
            for row in rows:
                if row["keyword"] in seen:
                    continue
                seen.add(row["keyword"])
                unique_rows.append(row)
                if len(unique_rows) >= max_keywords:
                    break
            if not unique_rows:
                raise RuntimeError("Chrome 扩展没有返回可解析的关键词挖掘结果")
            if on_progress:
                await on_progress(f"日常 Chrome 已提取 {len(unique_rows)} 条关键词挖掘结果")
            reported_total = result.get("totalResults")
            return {
                "seed_keyword": keyword,
                "marketplace": "US",
                "source_url": result.get("pageUrl"),
                "scraped_at": datetime.now(UTC).isoformat(),
                "coverage": {
                    "captured": len(unique_rows),
                    "reported_total": reported_total,
                    "pages_scraped": 1,
                    "complete": bool(
                        reported_total is not None
                        and len(unique_rows) >= int(reported_total)
                    ),
                },
                "keywords": unique_rows,
                "notes": [
                    "数据来自日常 Chrome 当前卖家精灵账号可见的关键词挖掘页面。",
                    "扩展只具备 sellersprite.com 页面访问权，不读取或导出 Cookie。",
                    "本接口按页面默认排序读取第一页，最多返回前 50 条。",
                ],
            }

    async def research_aba(
        self,
        query: str,
        *,
        query_type: str,
        max_keywords: int,
        on_progress: Callable[[str], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        async with self._lock:
            if on_progress:
                await on_progress("正在通过扩展打开 ABA 数据选品页")
            result = await self.bridge.request(
                "aba",
                {
                    "query": query,
                    "queryType": query_type,
                    "maxKeywords": max_keywords,
                },
                timeout=180,
            )
            rows = parse_aba_research_rows(result.get("rawRows") or [])
            seen: set[str] = set()
            unique_rows: list[dict[str, Any]] = []
            for row in rows:
                if row["keyword"] in seen:
                    continue
                seen.add(row["keyword"])
                unique_rows.append(row)
                if len(unique_rows) >= max_keywords:
                    break
            if not unique_rows:
                raise RuntimeError("Chrome 扩展没有返回可解析的 ABA 数据选品结果")
            if on_progress:
                await on_progress(f"日常 Chrome 已提取 {len(unique_rows)} 条 ABA 关键词结果")
            reported_total = result.get("totalResults")
            period = result.get("period") if isinstance(result.get("period"), dict) else {}
            product_coverage = (
                result.get("productCoverage")
                if isinstance(result.get("productCoverage"), dict)
                else {}
            )
            return {
                "query": query,
                "query_type": query_type,
                "marketplace": "US",
                "source_url": result.get("pageUrl"),
                "scraped_at": datetime.now(UTC).isoformat(),
                "period": period,
                "coverage": {
                    "captured": len(unique_rows),
                    "reported_total": reported_total,
                    "pages_scraped": 1,
                    "complete": bool(
                        reported_total is not None
                        and len(unique_rows) >= int(reported_total)
                    ),
                },
                "product_coverage": {
                    "keywords_with_products": int(product_coverage.get("keywordCount") or 0),
                    "top_asins": int(product_coverage.get("asinCount") or 0),
                    "keywords_with_details": int(
                        product_coverage.get("detailedKeywordCount") or 0
                    ),
                    "detail_keyword_limit": int(
                        product_coverage.get("detailKeywordLimit") or 0
                    ),
                },
                "keywords": unique_rows,
                "notes": [
                    "数据来自日常 Chrome 当前卖家精灵账号可见的 ABA 数据选品页面。",
                    "扩展只具备 sellersprite.com 页面访问权，不读取或导出 Cookie。",
                    "默认读取最新可用周，并按现排名升序返回第一页最多 50 条。",
                    "前 6 个关键词会额外读取前三 ASIN 的页面可见商品详情；其余关键词保留 ASIN、图片与点击/转化占比。",
                    "rank_change 为历史排名减当前排名：正数表示排名改善，负数表示排名下降。",
                ],
            }

    async def close(self) -> None:
        return None
