from typing import Any

from app.extension_browser import ChromeExtensionSellerSpriteBrowser


def metric_row() -> list[str]:
    metric = [""] * 19
    metric[2] = "9.50%\n50,644\n转化平稳词"
    metric[3] = "自然搜索词"
    metric[5] = "10"
    metric[6] = "11"
    metric[8] = "2,095"
    metric[9] = "234,037"
    metric[10] = "221"
    metric[11] = "36"
    metric[12] = "9,689\n4.14%"
    metric[13] = "5,439,031\n114,349"
    metric[14] = "2.6\n91,448"
    metric[15] = "372"
    metric[16] = "21.52%\n18.74%"
    metric[17] = "$0.88\n$1.12\n$1.31"
    return metric


def miner_metric_row() -> list[str]:
    metric = [""] * 17
    metric[3] = "Cell Phones & Accessories\nOffice Products"
    metric[5] = "100\n219"
    metric[6] = "234,037\n7,801"
    metric[7] = "9,689\n4.14%"
    metric[8] = "5,439,031\n114,349"
    metric[9] = "221"
    metric[10] = "36"
    metric[11] = "2.5\n93,757"
    metric[12] = "367"
    metric[13] = "20.34%\n18.24%"
    metric[14] = "$0.88\n$1.12\n$1.31"
    metric[15] = "$9.95\n71,223\n4.5"
    return metric


def aba_metric_row() -> list[str]:
    metric = [""] * 16
    metric[4] = "554,600"
    metric[5] = "40"
    metric[6] = "上周\n4周前\n12周前\n25\n20\n102"
    metric[9] = "14,243,969\n100,438"
    metric[10] = "$0.32\n$0.42\n$0.53"
    metric[11] = "724"
    metric[12] = "50"
    metric[13] = "点击\n转化\n6.31%\n3.20%\n3.64%\n3.67%\n3.21%\n1.21%"
    metric[14] = "JANSPORT\nThe North face\nadidas"
    return metric


class FakeBridge:
    connected = True

    def __init__(self) -> None:
        self.requests: list[tuple[str, dict[str, Any] | None]] = []

    async def request(
        self,
        action: str,
        params: dict[str, Any] | None = None,
        *,
        timeout: float = 60,
    ) -> dict[str, Any]:
        self.requests.append((action, params))
        if action == "status":
            return {
                "authenticated": True,
                "pageUrl": "https://www.sellersprite.com/v3/keyword-reverse/",
                "message": "登录态有效",
            }
        if action == "open":
            return {"pageUrl": "https://www.sellersprite.com/v3/keyword-reverse/"}
        if action == "mine":
            return {
                "rawRows": [
                    {
                        "metric": miner_metric_row(),
                        "keyword": "phone stand",
                        "translation": "手机支架",
                    }
                ],
                "totalResults": 5812,
                "pageUrl": "https://www.sellersprite.com/v3/keyword-miner/?q=phone%20stand",
            }
        if action == "aba":
            return {
                "rawRows": [
                    {
                        "metric": aba_metric_row(),
                        "keyword": "backpack",
                        "translation": "双肩包",
                        "detail": (
                            "所属类目: Clothing, Shoes & Jewelry Electronics "
                            "点击总占比:13.16% 转化总占比:8.08%"
                        ),
                        "topProducts": [
                            {
                                "asin": "B00ABC1234",
                                "imageUrl": "https://m.media-amazon.com/images/I/demo-1.jpg",
                                "clickRate": 0.0631,
                                "conversionRate": 0.032,
                            }
                        ],
                    }
                ],
                "totalResults": 199,
                "period": {
                    "interval": "按周",
                    "label": "2026第34周(08/16~08/22)",
                },
                "productCoverage": {
                    "keywordCount": 1,
                    "asinCount": 3,
                    "detailedKeywordCount": 1,
                    "detailKeywordLimit": 6,
                },
                "pageUrl": "https://www.sellersprite.com/v3/aba-research?q=B06XZTZ7GB",
            }
        return {
            "rawRows": [
                {"metric": metric_row(), "keyword": "phone stand", "translation": "手机支架"}
            ],
            "product": {"title": "Demo", "total_results": 1},
            "pagesScraped": 1,
            "pageUrl": "https://www.sellersprite.com/v3/keyword-reverse/",
        }


async def test_extension_adapter_status_and_scrape() -> None:
    bridge = FakeBridge()
    browser = ChromeExtensionSellerSpriteBrowser(bridge)  # type: ignore[arg-type]

    status = await browser.status()
    result = await browser.scrape(
        "B07Z82895W",
        filter_preset="all",
        max_keywords=50,
    )

    assert status["connected"] is True
    assert status["authenticated"] is True
    assert result["keywords"][0]["keyword"] == "phone stand"
    assert result["keywords"][0]["monthly_searches"] == 234037
    assert result["coverage"] == {
        "captured": 1,
        "reported_total": 1,
        "pages_scraped": 1,
        "complete": True,
    }
    assert bridge.requests[-1] == (
        "scrape",
        {"asin": "B07Z82895W", "filterPreset": "all", "maxKeywords": 50},
    )


async def test_extension_adapter_keyword_miner() -> None:
    bridge = FakeBridge()
    browser = ChromeExtensionSellerSpriteBrowser(bridge)  # type: ignore[arg-type]

    result = await browser.mine("phone stand", max_keywords=50)

    assert result["seed_keyword"] == "phone stand"
    assert result["coverage"] == {
        "captured": 1,
        "reported_total": 5812,
        "pages_scraped": 1,
        "complete": False,
    }
    assert result["keywords"][0]["monthly_searches"] == 234037
    assert result["keywords"][0]["ppc_mid"] == 1.12
    assert bridge.requests[-1] == (
        "mine",
        {"keyword": "phone stand", "maxKeywords": 50},
    )


async def test_extension_adapter_aba_research() -> None:
    bridge = FakeBridge()
    browser = ChromeExtensionSellerSpriteBrowser(bridge)  # type: ignore[arg-type]

    result = await browser.research_aba(
        "B06XZTZ7GB",
        query_type="asin",
        max_keywords=50,
    )

    assert result["query"] == "B06XZTZ7GB"
    assert result["query_type"] == "asin"
    assert result["period"] == {
        "interval": "按周",
        "label": "2026第34周(08/16~08/22)",
    }
    assert result["coverage"] == {
        "captured": 1,
        "reported_total": 199,
        "pages_scraped": 1,
        "complete": False,
    }
    assert result["keywords"][0]["weekly_searches"] == 554600
    assert result["keywords"][0]["rank_change_12w"] == 62
    assert result["keywords"][0]["top_products"][0]["asin"] == "B00ABC1234"
    assert result["product_coverage"] == {
        "keywords_with_products": 1,
        "top_asins": 3,
        "keywords_with_details": 1,
        "detail_keyword_limit": 6,
    }
    assert bridge.requests[-1] == (
        "aba",
        {"query": "B06XZTZ7GB", "queryType": "asin", "maxKeywords": 50},
    )
