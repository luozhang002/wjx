from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any


CSV_FIELDS = [
    "keyword",
    "translation",
    "category",
    "traffic_share_pct",
    "traffic_estimate",
    "traffic_types",
    "natural_rank",
    "ad_rank",
    "monthly_searches",
    "monthly_purchases",
    "purchase_rate_pct",
    "ppc_low",
    "ppc_mid",
    "ppc_high",
    "competing_products",
]


def _match_type(row: dict[str, Any]) -> str:
    keyword = row["keyword"]
    natural = row.get("natural_rank")
    purchases = row.get("monthly_purchases") or 0
    if len(keyword.split()) >= 4:
        return "精准"
    if (natural is not None and natural <= 30) or purchases >= 100:
        return "词组"
    return "广泛"


def write_artifacts(data: dict[str, Any], output_root: Path) -> dict[str, str]:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    directory = output_root / f"{data['asin']}-{stamp}"
    directory.mkdir(parents=True, exist_ok=True)

    raw_path = directory / "raw-data.json"
    raw_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    keyword_path = directory / "keywords.csv"
    with keyword_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in data["keywords"]:
            exported = {field: row.get(field) for field in CSV_FIELDS}
            exported["traffic_types"] = " | ".join(row.get("traffic_types") or [])
            writer.writerow(exported)

    ad_path = directory / "ad-plan.csv"
    with ad_path.open("w", encoding="utf-8-sig", newline="") as handle:
        fields = ["keyword", "match_type", "suggested_bid", "reason"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in data["keywords"]:
            writer.writerow(
                {
                    "keyword": row["keyword"],
                    "match_type": _match_type(row),
                    "suggested_bid": row.get("ppc_mid") or "",
                    "reason": f"月搜索量 {row.get('monthly_searches') or '-'}；自然排名 {row.get('natural_rank') or '-'}",
                }
            )

    top = sorted(
        data["keywords"], key=lambda item: item.get("monthly_searches") or 0, reverse=True
    )[:15]
    product = data.get("product") or {}
    coverage = data.get("coverage") or {}
    report_path = directory / "report.md"
    lines = [
        f"# {data['asin']} 卖家精灵关键词反查报告",
        "",
        f"- 站点：{data['marketplace']}",
        f"- 商品：{product.get('title') or '未识别'}",
        f"- 卖家：{product.get('seller') or '未识别'}",
        f"- 抓取：{coverage.get('captured', 0)} / {coverage.get('reported_total') or '未知'} 条",
        f"- 来源：{data.get('source_url')}",
        f"- 时间：{data.get('scraped_at')}",
        "",
        "## 月搜索量 Top 关键词",
        "",
        "| 关键词 | 月搜索量 | 月购买量 | 自然排名 | 广告排名 | PPC 中位 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in top:
        lines.append(
            "| {keyword} | {searches} | {purchases} | {natural} | {ad} | {ppc} |".format(
                keyword=row["keyword"].replace("|", "\\|"),
                searches=row.get("monthly_searches") or "-",
                purchases=row.get("monthly_purchases") or "-",
                natural=row.get("natural_rank") or "-",
                ad=row.get("ad_rank") or "-",
                ppc=row.get("ppc_mid") or "-",
            )
        )
    lines.extend(["", "## 数据说明", ""] + [f"- {note}" for note in data.get("notes", [])])
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return {
        "directory": directory.name,
        "report": report_path.name,
        "keywords": keyword_path.name,
        "ad_plan": ad_path.name,
        "raw_data": raw_path.name,
    }


def write_human_review_artifacts(
    artifacts: dict[str, str],
    output_root: Path,
    *,
    asin: str,
    analysis: str,
    continuation: str,
    reviews: list[dict[str, Any]],
) -> dict[str, str]:
    """保存人工意见，并在确认后的 Codex 轮次结束时生成最终执行报告。"""
    directory = output_root / artifacts["directory"]
    directory.mkdir(parents=True, exist_ok=True)

    history_path = directory / "human-reviews.json"
    history_path.write_text(
        json.dumps(reviews, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    artifacts["review_history"] = history_path.name

    if continuation.strip():
        final_path = directory / "reviewed-report.md"
        lines = [
            f"# {asin} 人工确认后的执行报告",
            "",
            "## 已确认的关键词分析",
            "",
            analysis.strip(),
            "",
            "## 人工确认记录",
            "",
        ]
        for index, review in enumerate(reviews, start=1):
            action = "同意并继续" if review.get("action") == "approve" else "退回修改"
            lines.extend(
                [
                    f"### 第 {index} 轮：{action}",
                    "",
                    f"- 时间：{review.get('created_at') or '未知'}",
                    f"- 意见：{review.get('comment') or '无补充意见'}",
                    "",
                ]
            )
        lines.extend(
            [
                "## Codex 确认后续执行方案",
                "",
                continuation.strip(),
                "",
            ]
        )
        final_path.write_text("\n".join(lines), encoding="utf-8")
        artifacts["reviewed_report"] = final_path.name

    return artifacts
