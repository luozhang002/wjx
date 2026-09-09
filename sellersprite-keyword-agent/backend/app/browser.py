from __future__ import annotations

import asyncio
import contextlib
import math
import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any, Protocol
from urllib.parse import urlencode, urlparse

from playwright.async_api import Browser, BrowserContext, Page, Playwright, TimeoutError as PlaywrightTimeoutError
from playwright.async_api import async_playwright

from .config import Settings


BASE_URL = "https://www.sellersprite.com/v3/keyword-reverse/"
KEYWORD_MINER_URL = "https://www.sellersprite.com/v3/keyword-miner/"
ABA_RESEARCH_URL = "https://www.sellersprite.com/v3/aba-research"
FILTER_LABELS = {"primary": "主要流量词", "long_tail": "精准长尾词"}


class BrowserLoginRequired(RuntimeError):
    pass


class BrowserAdapter(Protocol):
    mode: str

    async def status(self) -> dict[str, Any]: ...

    async def open_login(self) -> dict[str, Any]: ...

    async def scrape(
        self,
        asin: str,
        *,
        filter_preset: str,
        max_keywords: int,
        on_progress: Callable[[str], Awaitable[None]] | None = None,
    ) -> dict[str, Any]: ...

    async def mine(
        self,
        keyword: str,
        *,
        max_keywords: int,
        on_progress: Callable[[str], Awaitable[None]] | None = None,
    ) -> dict[str, Any]: ...

    async def research_aba(
        self,
        query: str,
        *,
        query_type: str,
        max_keywords: int,
        on_progress: Callable[[str], Awaitable[None]] | None = None,
    ) -> dict[str, Any]: ...

    async def close(self) -> None: ...


def _lines(value: str) -> list[str]:
    return [line.strip() for line in value.splitlines() if line.strip()]


def _number(value: str | None) -> float | int | None:
    if not value:
        return None
    match = re.search(r"-?\d[\d,]*(?:\.\d+)?", value)
    if not match:
        return None
    cleaned = match.group(0).replace(",", "")
    number = float(cleaned)
    return int(number) if number.is_integer() else number


def _percentage(value: str | None) -> float | None:
    number = _number(value)
    return float(number) if number is not None else None


def _rank(value: str | None) -> int | None:
    if not value or "无排名" in value:
        return None
    number = _number(value)
    return int(number) if number is not None else None


def _safe_product_image_url(value: Any) -> str | None:
    candidate = str(value or "").strip()
    if not candidate:
        return None
    try:
        parsed = urlparse(candidate)
    except ValueError:
        return None
    hostname = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not (
        hostname == "m.media-amazon.com"
        or hostname.endswith(".media-amazon.com")
        or hostname.endswith(".ssl-images-amazon.com")
    ):
        return None
    return candidate


def _rate_to_percentage(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return round(number * 100 if abs(number) <= 1 else number, 4)


def _aba_top_products(raw_products: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_products, list):
        return []
    products: list[dict[str, Any]] = []
    for index, raw in enumerate(raw_products[:3]):
        if not isinstance(raw, dict):
            continue
        detail = raw.get("detail") if isinstance(raw.get("detail"), dict) else {}
        asin = str(raw.get("asin") or detail.get("asin") or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{10}", asin):
            continue

        def text_value(*keys: str, max_length: int = 500) -> str | None:
            for key in keys:
                for source in (detail, raw):
                    value = source.get(key)
                    if value is not None and str(value).strip():
                        return str(value).strip()[:max_length]
            return None

        def number_value(*keys: str) -> float | int | None:
            for key in keys:
                for source in (detail, raw):
                    value = source.get(key)
                    if value is not None:
                        return _number(str(value))
            return None

        raw_subcategories = detail.get("subcategories", raw.get("subcategories"))
        subcategories = []
        if isinstance(raw_subcategories, list):
            for item in raw_subcategories[:5]:
                if not isinstance(item, dict):
                    continue
                label = str(item.get("label") or "").strip()
                if label:
                    subcategories.append(
                        {"label": label[:160], "rank": _number(str(item.get("rank") or ""))}
                    )
        products.append(
            {
                "position": index + 1,
                "asin": asin,
                "image_url": _safe_product_image_url(
                    raw.get("imageUrl")
                    or raw.get("image_url")
                    or detail.get("zoomImageUrl")
                    or detail.get("imageUrl")
                ),
                "amazon_url": f"https://www.amazon.com/dp/{asin}",
                "title": text_value("title"),
                "brand": text_value("brand"),
                "click_share_pct": _rate_to_percentage(
                    raw.get("clickRate", raw.get("click_share_pct"))
                ),
                "conversion_share_pct": _rate_to_percentage(
                    raw.get("conversionRate", raw.get("conversion_share_pct"))
                ),
                "seller_name": text_value("sellerName", "seller_name", max_length=200),
                "seller_country": text_value("sellerNation", "seller_country", max_length=80),
                "fulfillment": text_value("sellerType", "fulfillment", max_length=40),
                "seller_count": number_value("sellers", "seller_count"),
                "variation_count": number_value("variations", "variation_count"),
                "available_date": text_value("availableDate", "available_date", max_length=40),
                "units_sold_30d": number_value("totalUnits", "units_sold_30d"),
                "price": number_value("price"),
                "fba_fee": number_value("fba", "fba_fee"),
                "gross_margin_pct": number_value("profit", "gross_margin_pct"),
                "rating": number_value("rating"),
                "review_rate_pct": number_value(
                    "reviewRate", "reviewsRate", "review_rate_pct"
                ),
                "review_count": number_value("reviews", "review_count"),
                "bsr_rank": number_value("bsrRank", "bsr_rank"),
                "subcategories": subcategories,
                "detail_loaded": bool(detail),
            }
        )
    return products


def parse_table_rows(raw_rows: list[dict[str, Any]], category: str) -> list[dict[str, Any]]:
    """合并卖家精灵的指标表和关键词表。页面把一行拆成了两个同步 table。"""
    parsed: list[dict[str, Any]] = []
    for raw in raw_rows:
        metric = raw.get("metric") or []
        keyword = str(raw.get("keyword") or "").strip()
        if not keyword or len(metric) < 18:
            continue
        traffic = _lines(metric[2])
        purchases = _lines(metric[12])
        impressions = _lines(metric[13])
        supply = _lines(metric[14])
        concentration = _lines(metric[16])
        ppc = _lines(metric[17])
        parsed.append(
            {
                "keyword": keyword,
                "translation": raw.get("translation") or None,
                "category": category,
                "traffic_share_pct": _percentage(traffic[0] if traffic else None),
                "traffic_estimate": _number(traffic[1] if len(traffic) > 1 else None),
                "conversion_label": traffic[2] if len(traffic) > 2 and traffic[2] != "-" else None,
                "traffic_types": _lines(metric[3]),
                "natural_rank": _rank(metric[5]),
                "ad_rank": _rank(metric[6]),
                "aba_weekly_rank": _number(metric[8]),
                "monthly_searches": _number(metric[9]),
                "spr": _number(metric[10]),
                "title_density": _number(metric[11]),
                "monthly_purchases": _number(purchases[0] if purchases else None),
                "purchase_rate_pct": _percentage(purchases[1] if len(purchases) > 1 else None),
                "impressions": _number(impressions[0] if impressions else None),
                "clicks": _number(impressions[1] if len(impressions) > 1 else None),
                "supply_demand_ratio": _number(supply[0] if supply else None),
                "competing_products": _number(supply[1] if len(supply) > 1 else None),
                "ad_competitors": _number(metric[15]),
                "click_share_pct": _percentage(concentration[0] if concentration else None),
                "conversion_share_pct": _percentage(concentration[1] if len(concentration) > 1 else None),
                "ppc_low": _number(ppc[0] if ppc else None),
                "ppc_mid": _number(ppc[1] if len(ppc) > 1 else None),
                "ppc_high": _number(ppc[2] if len(ppc) > 2 else None),
            }
        )
    return parsed


def parse_keyword_miner_rows(raw_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """解析关键词挖掘表；该页面每行是一个包含 17 列的完整表格。"""
    parsed: list[dict[str, Any]] = []
    for raw in raw_rows:
        metric = raw.get("metric") or []
        keyword = str(raw.get("keyword") or "").strip()
        if not keyword or len(metric) < 17:
            continue
        relevance = _lines(metric[5])
        searches = _lines(metric[6])
        purchases = _lines(metric[7])
        impressions = _lines(metric[8])
        supply = _lines(metric[11])
        concentration = _lines(metric[13])
        ppc = _lines(metric[14])
        market = _lines(metric[15])
        market_numbers = [number for value in market if (number := _number(value)) is not None]
        parsed.append(
            {
                "keyword": keyword,
                "translation": raw.get("translation") or None,
                "categories": _lines(metric[3]),
                "relevance": _number(relevance[0] if relevance else None),
                "aba_monthly_rank": _number(relevance[1] if len(relevance) > 1 else None),
                "monthly_searches": _number(searches[0] if searches else None),
                "daily_searches": _number(searches[1] if len(searches) > 1 else None),
                "monthly_purchases": _number(purchases[0] if purchases else None),
                "purchase_rate_pct": _percentage(
                    purchases[1] if len(purchases) > 1 else None
                ),
                "impressions": _number(impressions[0] if impressions else None),
                "clicks": _number(impressions[1] if len(impressions) > 1 else None),
                "spr": _number(metric[9]),
                "title_density": _number(metric[10]),
                "supply_demand_ratio": _number(supply[0] if supply else None),
                "competing_products": _number(supply[1] if len(supply) > 1 else None),
                "ad_competitors": _number(metric[12]),
                "click_share_pct": _percentage(
                    concentration[0] if concentration else None
                ),
                "conversion_share_pct": _percentage(
                    concentration[1] if len(concentration) > 1 else None
                ),
                "ppc_low": _number(ppc[0] if ppc else None),
                "ppc_mid": _number(ppc[1] if len(ppc) > 1 else None),
                "ppc_high": _number(ppc[2] if len(ppc) > 2 else None),
                "market_price": market_numbers[0] if market_numbers else None,
                "market_review_count": market_numbers[1] if len(market_numbers) > 1 else None,
                "market_rating": market_numbers[-1] if len(market_numbers) > 2 else None,
            }
        )
    return parsed


def parse_aba_research_rows(raw_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """解析 ABA 数据选品页的关键词主行及其类目集中度明细行。"""
    parsed: list[dict[str, Any]] = []
    for raw in raw_rows:
        metric = raw.get("metric") or []
        keyword = str(raw.get("keyword") or "").strip()
        if not keyword or len(metric) < 16:
            continue
        current_rank = _rank(metric[5])
        historical_lines = _lines(metric[6])
        historical_ranks: list[int | None] = [
            int(number)
            for value in historical_lines
            if "周前" not in value and value != "上周" and (number := _number(value)) is not None
        ][:3]
        while len(historical_ranks) < 3:
            historical_ranks.append(None)
        impressions = _lines(metric[9])
        ppc = _lines(metric[10])
        concentration = [
            value for value in (_percentage(item) for item in _lines(metric[13])) if value is not None
        ]
        detail = str(raw.get("detail") or "")
        category_match = re.search(r"所属类目:\s*(.*?)\s+点击总占比:", detail)
        click_total_match = re.search(r"点击总占比:\s*([\d.]+)%", detail)
        conversion_total_match = re.search(r"转化总占比:\s*([\d.]+)%", detail)
        top_products = _aba_top_products(raw.get("topProducts"))

        def rank_change(history: int | None) -> int | None:
            if history is None or current_rank is None:
                return None
            return history - current_rank

        parsed.append(
            {
                "keyword": keyword,
                "translation": raw.get("translation") or None,
                "weekly_searches": _number(metric[4]),
                "current_rank": current_rank,
                "rank_1w_ago": historical_ranks[0],
                "rank_4w_ago": historical_ranks[1],
                "rank_12w_ago": historical_ranks[2],
                "rank_change_1w": rank_change(historical_ranks[0]),
                "rank_change_4w": rank_change(historical_ranks[1]),
                "rank_change_12w": rank_change(historical_ranks[2]),
                "impressions": _number(impressions[0] if impressions else None),
                "clicks": _number(impressions[1] if len(impressions) > 1 else None),
                "ppc_low": _number(ppc[0] if ppc else None),
                "ppc_mid": _number(ppc[1] if len(ppc) > 1 else None),
                "ppc_high": _number(ppc[2] if len(ppc) > 2 else None),
                "spr": _number(metric[11]),
                "title_density": _number(metric[12]),
                "top_product_shares": (
                    [
                        {
                            "position": product["position"],
                            "click_share_pct": product["click_share_pct"],
                            "conversion_share_pct": product["conversion_share_pct"],
                        }
                        for product in top_products
                    ]
                    if top_products
                    else [
                        {
                            "position": index + 1,
                            "click_share_pct": concentration[index * 2],
                            "conversion_share_pct": concentration[index * 2 + 1],
                        }
                        for index in range(min(3, len(concentration) // 2))
                    ]
                ),
                "top_products": top_products,
                "top_brands": _lines(metric[14]),
                "category_summary": category_match.group(1).strip() if category_match else None,
                "click_total_share_pct": (
                    float(click_total_match.group(1)) if click_total_match else None
                ),
                "conversion_total_share_pct": (
                    float(conversion_total_match.group(1)) if conversion_total_match else None
                ),
            }
        )
    return parsed


class SellerSpriteBrowser:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._lock = asyncio.Lock()
        self._remote = bool(settings.browser_cdp_url)

    @property
    def mode(self) -> str:
        return "cdp" if self._remote else "persistent"

    async def _launch(self) -> BrowserContext:
        if self._context:
            return self._context
        self.settings.browser_profile_dir.mkdir(parents=True, exist_ok=True)
        self._playwright = await async_playwright().start()
        if self.settings.browser_cdp_url:
            self._browser = await self._playwright.chromium.connect_over_cdp(
                self.settings.browser_cdp_url
            )
            if not self._browser.contexts:
                raise RuntimeError("CDP 浏览器没有可用的 BrowserContext")
            self._context = self._browser.contexts[0]
        else:
            self._context = await self._playwright.chromium.launch_persistent_context(
                user_data_dir=str(self.settings.browser_profile_dir),
                channel=self.settings.browser_channel or None,
                headless=self.settings.browser_headless,
                viewport={"width": 1500, "height": 980},
            )
        return self._context

    async def _page(self) -> Page:
        context = await self._launch()
        for page in context.pages:
            if "sellersprite.com" in page.url:
                return page
        return await context.new_page()

    async def status(self) -> dict[str, Any]:
        page_url = None
        authenticated = False
        if self._context:
            page = await self._page()
            page_url = page.url
            with contextlib.suppress(Exception):
                authenticated = await page.locator('.asin-info, img[alt="avatar"]').count() > 0
        return {
            "running": self._context is not None,
            "connected": self._context is not None,
            "mode": self.mode,
            "authenticated": authenticated,
            "page_url": page_url,
            "message": (
                "已验证卖家精灵查询结果可读取"
                if authenticated
                else (
                    "浏览器已启动；请确认卖家精灵已登录"
                    if self._context
                    else "请打开浏览器并完成卖家精灵登录"
                )
            ),
        }

    async def open_login(self) -> dict[str, Any]:
        async with self._lock:
            page = await self._page()
            await page.bring_to_front()
            if "sellersprite.com" not in page.url:
                await page.goto("https://www.sellersprite.com/v2/welcome", wait_until="domcontentloaded")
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
            page = await self._page()
            await page.bring_to_front()
            if on_progress:
                await on_progress("正在打开卖家精灵关键词反查页")
            await page.goto(BASE_URL, wait_until="domcontentloaded")
            try:
                search = page.locator("input[placeholder*='请输入单个ASIN']").first
                await search.wait_for(state="visible", timeout=20_000)
            except PlaywrightTimeoutError as exc:
                raise BrowserLoginRequired("卖家精灵登录态不可用，请先点击“打开登录浏览器”完成登录") from exc

            await search.fill(asin)
            if on_progress:
                await on_progress(f"已输入 ASIN {asin}，正在提交查询")
            await page.locator("button:has-text('立即查询')").first.click()
            try:
                await page.locator(".asin-info").wait_for(state="visible", timeout=45_000)
                await page.wait_for_function(
                    """expectedAsin => {
                        const currentAsin = new URL(location.href).searchParams.get('q')?.toUpperCase();
                        const rows = Array.from(document.querySelectorAll('table.el-table__body tbody tr'));
                        const metricRow = rows.find(row => row.querySelectorAll('td').length >= 18);
                        const keywordCell = rows
                            .map(row => row.querySelector('td:nth-child(2)'))
                            .find(cell => cell?.querySelector('[title]')?.getAttribute('title') || cell?.innerText.trim());
                        return currentAsin === expectedAsin && Boolean(metricRow) && Boolean(keywordCell);
                    }""",
                    asin,
                    timeout=45_000,
                )
            except PlaywrightTimeoutError as exc:
                if "/login" in page.url:
                    raise BrowserLoginRequired("卖家精灵登录已失效，请重新登录") from exc
                raise BrowserLoginRequired(
                    "未获得卖家精灵查询结果：请先确认登录态和套餐权限；若均正常，页面结构可能已变化"
                ) from exc

            if on_progress:
                await on_progress("结果页已加载，正在合并指标表与关键词表")

            if filter_preset in FILTER_LABELS:
                reset = page.locator("button:has-text('重置条件')").first
                if await reset.count():
                    await reset.click()
                await page.get_by_text(FILTER_LABELS[filter_preset], exact=True).first.click()
                await page.locator("button:has-text('开始筛选')").first.click()
                await page.wait_for_timeout(1200)

            summary = await page.evaluate(
                """() => {
                    const info = document.querySelector('.asin-info');
                    const text = info?.querySelector('.info')?.innerText || '';
                    const match = (pattern) => text.match(pattern)?.[1]?.trim() || null;
                    const totalText = document.body.innerText.match(/搜索结果数:\\s*([\\d,]+)/)?.[1];
                    return {
                        title: info?.querySelector('.title')?.getAttribute('title') || null,
                        seller: match(/卖家:\\s*([^\\n]+?)(?=\\s+BSR:|$)/),
                        price: match(/价格:\\s*([^\\s]+)/),
                        rating: match(/评分\\/评分数:\\s*([\\d.]+)/),
                        rating_count: match(/评分\\/评分数:\\s*[\\d.]+\\s*\\/\\s*([\\d,]+)/),
                        listed_at: match(/上架时间:\\s*([\\d-]+)/),
                        total_results: totalText ? Number(totalText.replaceAll(',', '')) : null,
                    };
                }"""
            )

            rows: list[dict[str, Any]] = []
            seen: set[str] = set()
            pages_scraped = 0
            max_pages = max(1, math.ceil(max_keywords / 50) + 1)
            while len(rows) < max_keywords and pages_scraped < max_pages:
                raw_rows = await self._extract_visible_rows(page)
                parsed = parse_table_rows(raw_rows, filter_preset)
                if not raw_rows:
                    raise RuntimeError("结果页未找到卖家精灵的指标表和关键词表")
                if not parsed:
                    metric_width = len(raw_rows[0].get("metric") or [])
                    raise RuntimeError(
                        f"结果表存在但无法解析：可见 {len(raw_rows)} 行，指标列数 {metric_width}"
                    )
                for row in parsed:
                    if row["keyword"] not in seen:
                        seen.add(row["keyword"])
                        rows.append(row)
                    if len(rows) >= max_keywords:
                        break
                pages_scraped += 1
                if on_progress:
                    await on_progress(
                        f"已提取 {len(rows)} 条关键词（第 {pages_scraped} 页）"
                    )
                next_button = page.locator("button:has-text('下一页')").first
                if len(rows) >= max_keywords or not await next_button.count():
                    break
                if await next_button.is_disabled():
                    break
                previous = rows[-1]["keyword"] if rows else ""
                await next_button.click()
                try:
                    await page.wait_for_function(
                        """previous => {
                            const cells = Array.from(document.querySelectorAll('table.el-table__body'))
                                .map(table => table.querySelector('tbody tr td:nth-child(2)'));
                            return cells.some(cell => {
                                const keyword = cell?.querySelector('[title]')?.getAttribute('title')
                                    || cell?.innerText.split('\\n')[0]?.trim();
                                return Boolean(keyword && keyword !== previous);
                            });
                        }""",
                        previous,
                        timeout=15_000,
                    )
                except PlaywrightTimeoutError:
                    break

            return {
                "asin": asin,
                "marketplace": "US",
                "source_url": page.url,
                "scraped_at": datetime.now(UTC).isoformat(),
                "filter_preset": filter_preset,
                "product": summary,
                "coverage": {
                    "captured": len(rows),
                    "reported_total": summary.get("total_results"),
                    "pages_scraped": pages_scraped,
                    "complete": bool(
                        summary.get("total_results") is not None
                        and len(rows) >= int(summary["total_results"])
                    ),
                },
                "keywords": rows,
                "notes": [
                    "数据来自当前卖家精灵账号可见页面。",
                    "页面把指标、关键词和操作列拆成三个同步表，适配器已按行索引合并。",
                    "当 captured 小于 reported_total 时，本次结果是按 max_keywords 截取的样本。",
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
            page = await self._page()
            await page.bring_to_front()
            if on_progress:
                await on_progress(f"正在打开卖家精灵 ABA 数据选品页：{query}")
            params = {
                "rankGrowthType": "W1",
                "size": 50,
                "page": 1,
                "market": "COM",
                "q": query,
                "reverseType": "W",
                "keywordBidMatchType": "exact",
                "order[field]": "searchfrequencyrank",
                "order[desc]": "false",
            }
            await page.goto(
                f"{ABA_RESEARCH_URL}?{urlencode(params)}",
                wait_until="domcontentloaded",
            )
            try:
                await page.locator("input[placeholder*='输入父(子)体ASIN或关键词']").first.wait_for(
                    state="visible", timeout=20_000
                )
                await page.wait_for_function(
                    """expected => {
                        const current = new URL(location.href).searchParams.get('q');
                        const rows = Array.from(document.querySelectorAll('table.el-table__body tbody tr'));
                        return current === expected && rows.some(row => row.querySelectorAll('td').length >= 16);
                    }""",
                    query,
                    timeout=50_000,
                )
            except PlaywrightTimeoutError as exc:
                if "/login" in page.url:
                    raise BrowserLoginRequired("卖家精灵登录已失效，请重新登录") from exc
                raise RuntimeError("ABA 数据选品结果等待超时，请检查套餐权限或页面结构") from exc

            raw_rows = await self._extract_aba_research_rows(page)
            rows = parse_aba_research_rows(raw_rows)[:max_keywords]
            if not rows:
                raise RuntimeError("ABA 数据选品结果表没有可解析的数据")
            summary = await page.evaluate(
                """() => {
                    const totalText = document.querySelector('.all-page-num')?.textContent || '';
                    const total = totalText.match(/[\\d,]+/)?.[0];
                    const selectors = Array.from(document.querySelectorAll('input[placeholder="请选择"]'))
                        .map(input => input.value).filter(Boolean);
                    return {
                        total_results: total ? Number(total.replaceAll(',', '')) : null,
                        marketplace_label: selectors[0] || null,
                        interval_label: selectors[1] || null,
                        period_label: selectors[2] || null,
                    };
                }"""
            )
            if on_progress:
                await on_progress(f"已提取 {len(rows)} 条 ABA 关键词结果")
            return {
                "query": query,
                "query_type": query_type,
                "marketplace": "US",
                "source_url": page.url,
                "scraped_at": datetime.now(UTC).isoformat(),
                "period": {
                    "interval": summary.get("interval_label"),
                    "label": summary.get("period_label"),
                },
                "coverage": {
                    "captured": len(rows),
                    "reported_total": summary.get("total_results"),
                    "pages_scraped": 1,
                    "complete": bool(
                        summary.get("total_results") is not None
                        and len(rows) >= int(summary["total_results"])
                    ),
                },
                "keywords": rows,
                "notes": [
                    "数据来自当前卖家精灵账号可见的 ABA 数据选品页面。",
                    "默认读取最新可用周，并按现排名升序返回第一页最多 50 条。",
                    "rank_change 为历史排名减当前排名：正数表示排名改善，负数表示排名下降。",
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
            page = await self._page()
            await page.bring_to_front()
            if on_progress:
                await on_progress(f"正在打开卖家精灵关键词挖掘页：{keyword}")
            query = urlencode({"q": keyword, "marketId": 1, "batch": 0})
            await page.goto(f"{KEYWORD_MINER_URL}?{query}", wait_until="domcontentloaded")
            try:
                await page.locator("input[placeholder*='输入关键词']").first.wait_for(
                    state="visible", timeout=20_000
                )
                await page.wait_for_function(
                    """expected => {
                        const current = new URL(location.href).searchParams.get('q');
                        const rows = Array.from(document.querySelectorAll('table.el-table__body tbody tr'));
                        return current === expected && rows.some(row => row.querySelectorAll('td').length >= 17);
                    }""",
                    keyword,
                    timeout=50_000,
                )
            except PlaywrightTimeoutError as exc:
                if "/login" in page.url:
                    raise BrowserLoginRequired("卖家精灵登录已失效，请重新登录") from exc
                raise RuntimeError("关键词挖掘结果等待超时，请检查套餐权限或页面结构") from exc

            raw_rows = await self._extract_keyword_miner_rows(page)
            rows = parse_keyword_miner_rows(raw_rows)[:max_keywords]
            if not rows:
                raise RuntimeError("关键词挖掘结果表没有可解析的数据")
            total_results = await page.evaluate(
                """() => {
                    const value = document.body.innerText.match(/搜索结果数:\\s*([\\d,]+)/)?.[1];
                    return value ? Number(value.replaceAll(',', '')) : null;
                }"""
            )
            if on_progress:
                await on_progress(f"已提取 {len(rows)} 条关键词挖掘结果")
            return {
                "seed_keyword": keyword,
                "marketplace": "US",
                "source_url": page.url,
                "scraped_at": datetime.now(UTC).isoformat(),
                "coverage": {
                    "captured": len(rows),
                    "reported_total": total_results,
                    "pages_scraped": 1,
                    "complete": bool(total_results is not None and len(rows) >= total_results),
                },
                "keywords": rows,
                "notes": [
                    "数据来自当前卖家精灵账号可见的关键词挖掘页面。",
                    "本接口按页面当前默认排序读取第一页，最多返回前 50 条。",
                    "当 captured 小于 reported_total 时，本次结果是截取样本。",
                ],
            }

    async def _extract_visible_rows(self, page: Page) -> list[dict[str, Any]]:
        return await page.evaluate(
            """() => {
                const tables = Array.from(document.querySelectorAll('table.el-table__body'));
                const tableProfiles = tables.map((table, index) => {
                    const rows = Array.from(table.querySelectorAll('tbody tr'));
                    const firstWidth = rows[0]?.querySelectorAll('td').length || 0;
                    const keywordScore = rows.reduce((score, row) => {
                        const cell = row.querySelector('td:nth-child(2)');
                        if (!cell) return score;
                        const hasTitle = Boolean(cell.querySelector('[title]')?.getAttribute('title'));
                        const hasText = Boolean(cell.innerText.trim());
                        return score + (hasTitle ? 1 : 0) + (hasText ? 2 : 0);
                    }, 0);
                    const fixedPenalty = table.parentElement?.className.includes('fixed') ? 1 : 0;
                    return {table, rows, index, firstWidth, keywordScore, fixedPenalty};
                }).filter(profile => profile.rows.length > 0);
                const metricProfile = tableProfiles
                    .filter(profile => profile.firstWidth >= 18)
                    .sort((left, right) => (
                        right.firstWidth - left.firstWidth
                        || left.fixedPenalty - right.fixedPenalty
                        || right.rows.length - left.rows.length
                        || left.index - right.index
                    ))[0];
                const keywordProfiles = [...tableProfiles].sort((left, right) => (
                    right.keywordScore - left.keywordScore
                    || right.rows.length - left.rows.length
                    || left.index - right.index
                ));
                const metrics = metricProfile?.rows || [];
                return metrics.map((row, index) => {
                    const keywordCell = keywordProfiles
                        .map(profile => profile.rows[index]?.querySelector('td:nth-child(2)'))
                        .find(cell => Boolean(cell?.innerText.trim()))
                        || row.querySelector('td:nth-child(2)');
                    const lines = (keywordCell?.innerText || '').split('\\n').map(v => v.trim()).filter(Boolean);
                    const titled = keywordCell?.querySelector('[title]')?.getAttribute('title');
                    const keyword = titled || lines[0] || '';
                    return {
                        metric: Array.from(row.querySelectorAll('td')).map(cell => cell.innerText.trim()),
                        keyword,
                        translation: lines.find(line => line !== keyword) || null,
                    };
                }).filter(row => row.keyword && row.metric.length >= 18);
            }"""
        )

    async def _extract_keyword_miner_rows(self, page: Page) -> list[dict[str, Any]]:
        return await page.evaluate(
            """() => {
                const profiles = Array.from(document.querySelectorAll('table.el-table__body'))
                    .map((table, index) => {
                        const rows = Array.from(table.querySelectorAll('tbody tr'));
                        return {
                            table,
                            rows,
                            index,
                            width: rows[0]?.querySelectorAll('td').length || 0,
                            fixed: table.parentElement?.className.includes('fixed') ? 1 : 0,
                        };
                    })
                    .filter(profile => profile.rows.length > 0 && profile.width >= 17)
                    .sort((left, right) => (
                        right.width - left.width
                        || left.fixed - right.fixed
                        || right.rows.length - left.rows.length
                        || left.index - right.index
                    ));
                const rows = profiles[0]?.rows || [];
                return rows.map(row => {
                    const cells = Array.from(row.querySelectorAll('td'));
                    const keywordCell = cells[1];
                    const keyword = keywordCell?.querySelector('[title]')?.getAttribute('title')
                        || keywordCell?.innerText.split('\\n')[0]?.replace(/\\s+AC$/, '').trim()
                        || '';
                    const lines = (keywordCell?.innerText || '').split('\\n')
                        .map(value => value.trim()).filter(Boolean);
                    const translation = [...lines].reverse().find(
                        value => value !== keyword && value !== 'AC' && value !== `${keyword} AC`
                    ) || null;
                    return {
                        metric: cells.map(cell => cell.innerText.trim()),
                        keyword,
                        translation,
                    };
                }).filter(row => row.keyword && row.metric.length >= 17);
            }"""
        )

    async def _extract_aba_research_rows(self, page: Page) -> list[dict[str, Any]]:
        return await page.evaluate(
            """() => {
                const profiles = Array.from(document.querySelectorAll('table.el-table__body'))
                    .map((table, index) => ({
                        table,
                        rows: Array.from(table.querySelectorAll('tbody tr')),
                        index,
                        fixed: table.parentElement?.className.includes('fixed') ? 1 : 0,
                    }))
                    .filter(profile => profile.rows.some(row => row.querySelectorAll('td').length >= 16))
                    .sort((left, right) => (
                        left.fixed - right.fixed
                        || right.rows.length - left.rows.length
                        || left.index - right.index
                    ));
                const rows = profiles[0]?.rows || [];
                const results = [];
                for (let index = 0; index < rows.length; index += 1) {
                    const row = rows[index];
                    const cells = Array.from(row.querySelectorAll('td'));
                    if (cells.length < 16) continue;
                    const keywordCell = cells[2];
                    const keyword = keywordCell?.querySelector('[title]')?.getAttribute('title')
                        || keywordCell?.innerText.split('\\n')[0]?.trim()
                        || '';
                    const lines = (keywordCell?.innerText || '').split('\\n')
                        .map(value => value.trim()).filter(Boolean);
                    const translation = [...lines].reverse().find(value => value !== keyword) || null;
                    const detailRow = rows[index + 1];
                    const detail = detailRow?.querySelectorAll('td').length === 1
                        ? detailRow.innerText.trim()
                        : '';
                    results.push({
                        metric: cells.map(cell => cell.innerText.trim()),
                        keyword,
                        translation,
                        detail,
                    });
                }
                return results.filter(row => row.keyword && row.metric.length >= 16);
            }"""
        )

    async def close(self) -> None:
        if self._context and not self._remote:
            await self._context.close()
        self._context = None
        self._browser = None
        if self._playwright:
            await self._playwright.stop()
        self._playwright = None
