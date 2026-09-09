#!/usr/bin/env python3
"""Turn normalized SellerSprite keyword data into local Markdown and CSV reports."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable


CSV_FIELDS = [
    ("asin", "ASIN"),
    ("title", "产品标题"),
    ("keyword", "关键词"),
    ("category", "分类"),
    ("seller_tag", "卖家精灵标签"),
    ("traffic_share", "流量占比"),
    ("traffic_estimate", "流量预估"),
    ("natural_rank", "自然排名"),
    ("ad_rank", "广告排名"),
    ("monthly_search", "月搜索量"),
    ("monthly_purchases", "月购买量"),
    ("purchase_rate", "购买率"),
    ("ppc_low", "PPC低位"),
    ("ppc_mid", "PPC中位"),
    ("ppc_high", "PPC高位"),
    ("suggested_bid", "建议起始竞价"),
    ("relevance", "相关性"),
    ("ad_action", "建议动作"),
    ("notes", "备注"),
]

CATEGORY_ORDER = {"core": 0, "long-tail": 1, "supplemental": 2, "low-priority": 3}
RELEVANCE_ORDER = {"high": 0, "medium": 1, "low": 2}
ACTION_ORDER = {"exact": 0, "phrase": 1, "low-bid-test": 2, "negative-review": 3}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Input JSON path, or - for stdin")
    parser.add_argument("--output-dir", required=True, help="Directory for generated files")
    parser.add_argument("--overwrite", action="store_true", help="Replace known report files")
    return parser.parse_args()


def read_payload(source: str) -> dict[str, Any]:
    if source == "-":
        payload = json.load(sys.stdin)
    else:
        with Path(source).open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    if not isinstance(payload, dict) or not isinstance(payload.get("asins"), list):
        raise ValueError("Input JSON must contain an 'asins' array")
    return payload


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def normalize_keyword(value: Any) -> str:
    return clean_text(value).casefold()


def parse_number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = clean_text(value).replace(",", "")
    if not text or text in {"-", "--", "n/a", "N/A"}:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    return float(match.group()) if match else None


def suggested_bid(row: dict[str, Any]) -> str:
    low = parse_number(row.get("ppc_low"))
    mid = parse_number(row.get("ppc_mid"))
    if mid is None:
        return ""
    bid = mid * 0.8
    if low is not None:
        bid = max(low, bid)
    return f"${bid:.2f}"


def completeness(row: dict[str, Any]) -> int:
    fields = (
        "traffic_share",
        "monthly_search",
        "monthly_purchases",
        "purchase_rate",
        "ppc_mid",
        "natural_rank",
        "ad_rank",
    )
    return sum(bool(clean_text(row.get(field))) for field in fields)


def merge_rows(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    primary, secondary = (new, old) if completeness(new) > completeness(old) else (old, new)
    merged = dict(primary)
    for key, value in secondary.items():
        if not clean_text(merged.get(key)) and clean_text(value):
            merged[key] = value
    notes = [clean_text(old.get("notes")), clean_text(new.get("notes"))]
    merged["notes"] = "；".join(dict.fromkeys(note for note in notes if note))
    return merged


def normalize_payload(payload: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    flattened: list[dict[str, Any]] = []
    normalized_asins: list[dict[str, Any]] = []
    seen_asins: set[str] = set()

    for product in payload.get("asins", []):
        if not isinstance(product, dict):
            continue
        asin = clean_text(product.get("asin")).upper()
        if not re.fullmatch(r"[A-Z0-9]{10}", asin):
            raise ValueError(f"Invalid ASIN in input: {asin or '<empty>'}")
        if asin in seen_asins:
            raise ValueError(f"Duplicate ASIN object in input: {asin}")
        seen_asins.add(asin)

        deduped: dict[str, dict[str, Any]] = {}
        for raw_row in product.get("keywords", []):
            if not isinstance(raw_row, dict):
                continue
            keyword = clean_text(raw_row.get("keyword"))
            norm = normalize_keyword(keyword)
            if not norm:
                continue
            row = {key: clean_text(value) for key, value in raw_row.items()}
            row["keyword"] = keyword
            row["asin"] = asin
            row["title"] = clean_text(product.get("title"))
            row["category"] = row.get("category") or "supplemental"
            row["relevance"] = row.get("relevance") or "medium"
            row["ad_action"] = row.get("ad_action") or "low-bid-test"
            row["suggested_bid"] = suggested_bid(row)
            deduped[norm] = merge_rows(deduped[norm], row) if norm in deduped else row

        product_copy = dict(product)
        product_copy["asin"] = asin
        product_copy["keywords"] = list(deduped.values())
        normalized_asins.append(product_copy)
        flattened.extend(product_copy["keywords"])

    if not normalized_asins:
        raise ValueError("Input contains no valid ASIN objects")

    normalized = dict(payload)
    normalized["asins"] = normalized_asins
    return normalized, flattened


def sort_key(row: dict[str, Any]) -> tuple[Any, ...]:
    search = parse_number(row.get("monthly_search")) or 0
    purchase_rate = parse_number(row.get("purchase_rate")) or 0
    return (
        ACTION_ORDER.get(clean_text(row.get("ad_action")), 9),
        RELEVANCE_ORDER.get(clean_text(row.get("relevance")), 9),
        CATEGORY_ORDER.get(clean_text(row.get("category")), 9),
        -purchase_rate,
        -search,
        normalize_keyword(row.get("keyword")),
    )


def write_csv(path: Path, rows: Iterable[dict[str, Any]], fields: list[tuple[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[label for _, label in fields])
        writer.writeheader()
        for row in rows:
            writer.writerow({label: clean_text(row.get(key)) for key, label in fields})


def markdown_cell(value: Any) -> str:
    return clean_text(value).replace("|", "\\|") or "-"


def markdown_table(headers: list[str], rows: Iterable[Iterable[Any]]) -> list[str]:
    output = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    output.extend("| " + " | ".join(markdown_cell(value) for value in row) + " |" for row in rows)
    return output


def build_overlaps(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[normalize_keyword(row.get("keyword"))].append(row)

    overlaps: list[dict[str, Any]] = []
    for norm, group in groups.items():
        asins = sorted({clean_text(row.get("asin")) for row in group if clean_text(row.get("asin"))})
        if len(asins) < 2:
            continue
        searches = [value for value in (parse_number(row.get("monthly_search")) for row in group) if value is not None]
        rates = [value for value in (parse_number(row.get("purchase_rate")) for row in group) if value is not None]
        best_action = min(
            (clean_text(row.get("ad_action")) for row in group),
            key=lambda action: ACTION_ORDER.get(action, 9),
        )
        overlaps.append(
            {
                "keyword": clean_text(group[0].get("keyword")) or norm,
                "asin_count": len(asins),
                "asins": ", ".join(asins),
                "max_monthly_search": f"{max(searches):,.0f}" if searches else "",
                "average_purchase_rate": f"{sum(rates) / len(rates):.2f}%" if rates else "",
                "ad_action": best_action,
                "notes": "同时出现在多个 ASIN，优先复核相关性与指标一致性",
            }
        )
    return sorted(overlaps, key=lambda row: (-row["asin_count"], -(parse_number(row["max_monthly_search"]) or 0), normalize_keyword(row["keyword"])))


def report_rows(rows: list[dict[str, Any]], categories: set[str], limit: int = 20) -> list[list[str]]:
    selected = [row for row in rows if clean_text(row.get("category")) in categories]
    selected.sort(key=sort_key)
    return [
        [
            clean_text(row.get("keyword")),
            clean_text(row.get("monthly_search")),
            clean_text(row.get("purchase_rate")),
            clean_text(row.get("ppc_mid")),
            clean_text(row.get("suggested_bid")),
            clean_text(row.get("ad_action")),
            clean_text(row.get("notes")),
        ]
        for row in selected[:limit]
    ]


def build_markdown(payload: dict[str, Any], flattened: list[dict[str, Any]], overlaps: list[dict[str, Any]]) -> str:
    lines = [
        "# SellerSprite ASIN 关键词报告",
        "",
        f"- 查询时间：{markdown_cell(payload.get('generated_at'))}",
        f"- 站点：{markdown_cell(payload.get('marketplace'))}",
        f"- 数据来源：{markdown_cell(payload.get('source') or 'SellerSprite keyword reverse')}",
        f"- ASIN 数量：{len(payload['asins'])}",
        f"- 去重后关键词记录：{len(flattened)}",
        "",
        "## 产品概览",
        "",
    ]
    lines.extend(
        markdown_table(
            ["ASIN", "产品", "卖家", "价格", "流量词", "自然词", "广告词", "已采集"],
            [
                [
                    product.get("asin"),
                    product.get("title"),
                    product.get("seller"),
                    product.get("price"),
                    product.get("total_keywords"),
                    product.get("natural_keywords"),
                    product.get("ad_keywords"),
                    len(product.get("keywords", [])),
                ]
                for product in payload["asins"]
            ],
        )
    )

    headers = ["关键词", "月搜索量", "购买率", "PPC中位", "建议起始价", "动作", "备注"]
    for product in payload["asins"]:
        rows = list(product.get("keywords", []))
        lines.extend(["", f"## {product['asin']} — {markdown_cell(product.get('title'))}", ""])
        sections = [
            ("核心大词", {"core"}),
            ("高意向长尾词", {"long-tail"}),
            ("补充机会词", {"supplemental"}),
            ("低优先级与待否定复核", {"low-priority"}),
        ]
        for title, categories in sections:
            selected = report_rows(rows, categories)
            if not selected:
                continue
            lines.extend([f"### {title}", ""])
            lines.extend(markdown_table(headers, selected))
            lines.append("")

    if overlaps:
        lines.extend(["## 多 ASIN 关键词交集", ""])
        lines.extend(
            markdown_table(
                ["关键词", "ASIN数", "ASIN", "最高月搜索量", "平均购买率", "建议动作"],
                [
                    [
                        row["keyword"],
                        row["asin_count"],
                        row["asins"],
                        row["max_monthly_search"],
                        row["average_purchase_rate"],
                        row["ad_action"],
                    ]
                    for row in overlaps[:50]
                ],
            )
        )
        lines.append("")

    lines.extend(
        [
            "## 使用说明",
            "",
            "- 搜索量、购买率和 PPC 是查询时点的 SellerSprite 关键词指标，不等同于目标 ASIN 自身广告转化率。",
            "- 建议起始竞价按 PPC 中位价的 80% 计算，且不低于 PPC 低位价；应结合实际点击、订单和 ACOS 调整。",
            "- `negative-review` 表示建议人工复核否定，不会自动修改 Amazon 广告。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    payload = read_payload(args.input)
    payload, flattened = normalize_payload(payload)
    flattened.sort(key=lambda row: (clean_text(row.get("asin")),) + sort_key(row))
    overlaps = build_overlaps(flattened) if len(payload["asins"]) > 1 else []

    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    target_names = ["report.md", "keywords.csv", "ad-plan.csv", "raw-data.json"]
    if overlaps:
        target_names.append("keyword-overlap.csv")
    collisions = [name for name in target_names if (output_dir / name).exists()]
    if collisions and not args.overwrite:
        raise FileExistsError(
            "Refusing to overwrite existing report files: " + ", ".join(collisions) + ". Use --overwrite only when intended."
        )

    with (output_dir / "raw-data.json").open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    write_csv(output_dir / "keywords.csv", flattened, CSV_FIELDS)
    write_csv(output_dir / "ad-plan.csv", sorted(flattened, key=sort_key), CSV_FIELDS)

    if overlaps:
        overlap_fields = [
            ("keyword", "关键词"),
            ("asin_count", "ASIN数量"),
            ("asins", "ASIN列表"),
            ("max_monthly_search", "最高月搜索量"),
            ("average_purchase_rate", "平均购买率"),
            ("ad_action", "建议动作"),
            ("notes", "备注"),
        ]
        write_csv(output_dir / "keyword-overlap.csv", overlaps, overlap_fields)

    (output_dir / "report.md").write_text(build_markdown(payload, flattened, overlaps), encoding="utf-8")
    print(json.dumps({"output_dir": str(output_dir), "asin_count": len(payload["asins"]), "keyword_count": len(flattened), "overlap_count": len(overlaps)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, FileNotFoundError, FileExistsError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)
