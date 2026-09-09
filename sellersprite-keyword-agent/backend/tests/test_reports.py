import csv
import json
from pathlib import Path

from app.reports import write_artifacts, write_human_review_artifacts


def test_write_artifacts(tmp_path: Path) -> None:
    data = {
        "asin": "B07Z82895W",
        "marketplace": "US",
        "source_url": "https://www.sellersprite.com/v3/keyword-reverse/",
        "scraped_at": "2026-08-24T00:00:00+00:00",
        "product": {"title": "Phone stand", "seller": "Example"},
        "coverage": {"captured": 1, "reported_total": 10},
        "notes": ["仅为样本"],
        "keywords": [
            {
                "keyword": "phone stand",
                "translation": "手机支架",
                "category": "all",
                "traffic_share_pct": 10,
                "traffic_estimate": 100,
                "traffic_types": ["自然搜索词"],
                "natural_rank": 10,
                "ad_rank": None,
                "monthly_searches": 2000,
                "monthly_purchases": 50,
                "purchase_rate_pct": 2.5,
                "ppc_low": 1,
                "ppc_mid": 2,
                "ppc_high": 3,
                "competing_products": 1000,
            }
        ],
    }

    artifacts = write_artifacts(data, tmp_path)
    directory = tmp_path / artifacts["directory"]

    assert json.loads((directory / artifacts["raw_data"]).read_text())["asin"] == "B07Z82895W"
    with (directory / artifacts["keywords"]).open(encoding="utf-8-sig") as handle:
        assert next(csv.DictReader(handle))["keyword"] == "phone stand"
    assert "月搜索量 Top 关键词" in (directory / artifacts["report"]).read_text()

    updated = write_human_review_artifacts(
        artifacts,
        tmp_path,
        asin="B07Z82895W",
        analysis="优先测试 phone stand。",
        continuation="先创建精准匹配广告组。",
        reviews=[
            {
                "action": "approve",
                "comment": "控制首周预算",
                "created_at": "2026-08-24T01:00:00+00:00",
            }
        ],
    )

    history = json.loads((directory / updated["review_history"]).read_text())
    final_report = (directory / updated["reviewed_report"]).read_text()
    assert history[0]["comment"] == "控制首周预算"
    assert "人工确认后的执行报告" in final_report
    assert "先创建精准匹配广告组" in final_report
