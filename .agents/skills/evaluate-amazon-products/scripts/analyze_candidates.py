#!/usr/bin/env python3
"""计算 Amazon 候选品经济性、加权评分和筛选结论。

脚本只使用 Python 标准库，不负责采集站点数据；它根据用户或智能体准备的、
有证据支持的 CSV 输入执行已披露公式。
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


IDENTITY_FIELDS = [
    "candidate_id",
    "product_name",
    "asin_or_keyword",
    "marketplace",
    "fulfillment",
    "currency",
]

MONEY_FIELDS = [
    "price",
    "unit_cost",
    "prep_pack",
    "domestic_freight",
    "international_freight",
    "duty_tax",
    "amazon_inbound",
    "fulfillment_fee",
    "storage_fee",
    "other_variable_cost",
]

RATE_FIELDS = [
    "referral_fee_rate",
    "returns_allowance_rate",
    "ad_spend_rate",
    "discount_rate",
]

OPTIONAL_NUMBER_FIELDS = ["monthly_units", "initial_order_qty", "launch_budget"]

SCORE_WEIGHTS = {
    "demand_quality": 0.20,
    "competition_accessibility": 0.15,
    "economics_score": 0.25,
    "differentiation": 0.15,
    "trend_stability": 0.10,
    "operations": 0.10,
    "evidence_confidence": 0.05,
}

OTHER_REQUIRED_FIELDS = [
    "risk_penalty",
    "gate_status",
    "gate_reason",
    "evidence_notes",
    "sources",
]

DERIVED_FIELDS = [
    "rank",
    "landed_cost",
    "referral_fee",
    "returns_allowance",
    "ad_spend",
    "discount_cost",
    "base_profit",
    "base_margin",
    "base_roi",
    "break_even_ad_rate",
    "monthly_profit",
    "capital_required",
    "payback_months",
    "conservative_profit",
    "conservative_margin",
    "conservative_roi",
    "weighted_base_score",
    "final_score",
    "preliminary_decision",
    "decision_reason",
    "validation_warnings",
]


class RowError(ValueError):
    """与某个候选品数据行相关的校验错误。"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "根据 Amazon 候选品 CSV 计算单件经济模型、压力情景、机会评分和初步筛选结论。"
        )
    )
    parser.add_argument("input_csv", type=Path, help="UTF-8 编码的候选品 CSV")
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("ranked-candidates.csv"),
        help="排序后的 CSV 输出路径（默认：ranked-candidates.csv）",
    )
    parser.add_argument(
        "--output-report",
        type=Path,
        default=Path("selection-report.md"),
        help="Markdown 汇总报告路径（默认：selection-report.md）",
    )
    parser.add_argument(
        "--price-drop",
        type=float,
        default=0.05,
        help="保守情景下实现售价下降比例，使用小数（默认：0.05）",
    )
    parser.add_argument(
        "--cost-increase",
        type=float,
        default=0.10,
        help="保守情景下固定变动成本上升比例，使用小数（默认：0.10）",
    )
    parser.add_argument(
        "--ad-rate-increase",
        type=float,
        default=0.25,
        help="保守情景下广告率相对上升比例（默认：0.25）",
    )
    parser.add_argument(
        "--min-conservative-margin",
        type=float,
        default=0.10,
        help="筛选使用的最低保守净利率，使用小数（默认：0.10）",
    )
    parser.add_argument("--quiet", action="store_true", help="不输出成功提示")
    args = parser.parse_args()

    bounded = {
        "--price-drop": (args.price_drop, 0.0, 0.95),
        "--cost-increase": (args.cost_increase, 0.0, 10.0),
        "--ad-rate-increase": (args.ad_rate_increase, 0.0, 10.0),
        "--min-conservative-margin": (args.min_conservative_margin, -1.0, 1.0),
    }
    for name, (value, lower, upper) in bounded.items():
        if not math.isfinite(value) or not lower <= value <= upper:
            parser.error(f"{name} 必须介于 {lower} 和 {upper} 之间")
    return args


def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def number(
    row: dict[str, str],
    field: str,
    *,
    required: bool = True,
    default: float | None = None,
    minimum: float | None = 0.0,
    maximum: float | None = None,
) -> float | None:
    raw = clean(row.get(field))
    if not raw:
        if required:
            raise RowError(f"{field} 为必填字段")
        return default
    if any(symbol in raw for symbol in ("$", "¥", "€", "£", ",")):
        raise RowError(f"{field} 必须是不含货币符号和逗号的普通数字")
    try:
        value = float(raw)
    except ValueError as exc:
        raise RowError(f"{field} 必须是数字，当前值为 {raw!r}") from exc
    if not math.isfinite(value):
        raise RowError(f"{field} 必须是有限数值")
    if minimum is not None and value < minimum:
        raise RowError(f"{field} 不得小于 {minimum}")
    if maximum is not None and value > maximum:
        raise RowError(f"{field} 不得大于 {maximum}")
    return value


def rate(row: dict[str, str], field: str) -> float:
    raw = clean(row.get(field))
    if not raw:
        raise RowError(f"{field} 为必填字段")
    if raw.endswith("%"):
        try:
            value = float(raw[:-1].strip()) / 100.0
        except ValueError as exc:
            raise RowError(f"{field} 必须是小数或百分比，当前值为 {raw!r}") from exc
    else:
        try:
            value = float(raw)
        except ValueError as exc:
            raise RowError(f"{field} 必须是小数或百分比，当前值为 {raw!r}") from exc
        if value > 1:
            raise RowError(f"{field}={raw!r} 含义不明确；请填写 0.15 或 15%，不要填写 15")
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise RowError(f"{field} 必须介于 0 和 1 之间")
    return value


def required_text(row: dict[str, str], field: str) -> str:
    value = clean(row.get(field))
    if not value:
        raise RowError(f"{field} 为必填字段")
    return value


def money(value: float | None) -> str:
    return "" if value is None else f"{value:.2f}"


def ratio(value: float | None) -> str:
    return "" if value is None else f"{value:.4f}"


def score_text(value: float) -> str:
    return f"{value:.2f}"


def safe_divide(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator > 0 else None


def economics(
    values: dict[str, float],
    rates: dict[str, float],
    *,
    price_multiplier: float = 1.0,
    fixed_cost_multiplier: float = 1.0,
    ad_rate_multiplier: float = 1.0,
) -> dict[str, float | None]:
    price = values["price"] * price_multiplier
    landed_cost = sum(
        values[field]
        for field in (
            "unit_cost",
            "prep_pack",
            "domestic_freight",
            "international_freight",
            "duty_tax",
            "amazon_inbound",
        )
    ) * fixed_cost_multiplier
    referral_fee = price * rates["referral_fee_rate"]
    fulfillment_fee = values["fulfillment_fee"] * fixed_cost_multiplier
    storage_fee = values["storage_fee"] * fixed_cost_multiplier
    returns_allowance = price * rates["returns_allowance_rate"]
    ad_spend = price * rates["ad_spend_rate"] * ad_rate_multiplier
    discount_cost = price * rates["discount_rate"]
    other_variable_cost = values["other_variable_cost"] * fixed_cost_multiplier
    profit = (
        price
        - landed_cost
        - referral_fee
        - fulfillment_fee
        - storage_fee
        - returns_allowance
        - ad_spend
        - discount_cost
        - other_variable_cost
    )
    contribution_before_ads = profit + ad_spend
    return {
        "price": price,
        "landed_cost": landed_cost,
        "referral_fee": referral_fee,
        "fulfillment_fee": fulfillment_fee,
        "storage_fee": storage_fee,
        "returns_allowance": returns_allowance,
        "ad_spend": ad_spend,
        "discount_cost": discount_cost,
        "other_variable_cost": other_variable_cost,
        "profit": profit,
        "margin": safe_divide(profit, price),
        "roi": safe_divide(profit, landed_cost),
        "break_even_ad_rate": safe_divide(contribution_before_ads, price),
    }


def preliminary_decision(
    gate_status: str,
    base_profit: float,
    conservative_margin: float | None,
    min_conservative_margin: float,
    final_score: float,
    evidence_confidence: float,
) -> tuple[str, str]:
    if gate_status == "REJECT":
        return "NO-GO", "存在 REJECT 硬性门槛"
    if gate_status == "HOLD":
        return "HOLD", "存在尚未解决的硬性门槛"
    if base_profit <= 0:
        return "NO-GO", "基准单件利润不为正"
    if conservative_margin is None or conservative_margin < min_conservative_margin:
        return "HOLD", "保守净利率低于设定底线"
    if final_score >= 75 and evidence_confidence >= 7:
        return "VALIDATE", "评分和证据达到验证区间"
    if final_score >= 60:
        if evidence_confidence < 7:
            return "TEST", "机会有潜力，但证据置信度低于 7"
        return "TEST", "评分达到测试区间"
    if final_score >= 45:
        return "WATCH", "评分达到观察区间"
    return "NO-GO", "最终分低于 45"


def analyze_row(
    row: dict[str, str],
    *,
    price_drop: float,
    cost_increase: float,
    ad_rate_increase: float,
    min_conservative_margin: float,
) -> dict[str, str]:
    for field in ("candidate_id", "product_name", "marketplace", "fulfillment", "currency"):
        required_text(row, field)

    values: dict[str, float] = {}
    for field in MONEY_FIELDS:
        parsed = number(row, field)
        assert parsed is not None
        values[field] = parsed
    if values["price"] <= 0:
        raise RowError("price 必须大于 0")

    rates = {field: rate(row, field) for field in RATE_FIELDS}
    optional = {
        field: number(row, field, required=False, default=None)
        for field in OPTIONAL_NUMBER_FIELDS
    }
    scores = {
        field: number(row, field, minimum=0.0, maximum=10.0)
        for field in SCORE_WEIGHTS
    }
    assert all(value is not None for value in scores.values())
    risk_penalty = number(row, "risk_penalty", minimum=0.0, maximum=20.0)
    assert risk_penalty is not None

    gate_status = required_text(row, "gate_status").upper()
    if gate_status not in {"PASS", "HOLD", "REJECT"}:
        raise RowError("gate_status 必须是 PASS、HOLD 或 REJECT")
    gate_reason = clean(row.get("gate_reason"))
    if gate_status in {"HOLD", "REJECT"} and not gate_reason:
        raise RowError("gate_status 为 HOLD 或 REJECT 时，gate_reason 为必填字段")

    base = economics(values, rates)
    conservative = economics(
        values,
        rates,
        price_multiplier=1.0 - price_drop,
        fixed_cost_multiplier=1.0 + cost_increase,
        ad_rate_multiplier=1.0 + ad_rate_increase,
    )

    weighted_base_score = sum(
        float(scores[field]) * weight for field, weight in SCORE_WEIGHTS.items()
    ) * 10.0
    final_score = max(0.0, weighted_base_score - risk_penalty)
    evidence_confidence = float(scores["evidence_confidence"])
    decision, reason = preliminary_decision(
        gate_status,
        float(base["profit"]),
        conservative["margin"],
        min_conservative_margin,
        final_score,
        evidence_confidence,
    )

    warnings: list[str] = []
    if not clean(row.get("sources")):
        warnings.append("未记录来源")
    if not clean(row.get("evidence_notes")):
        warnings.append("未记录证据说明")
    if evidence_confidence >= 7 and not clean(row.get("sources")):
        warnings.append("证据置信度较高，但来源为空，两者冲突")
    if float(scores["economics_score"]) >= 7 and (
        conservative["margin"] is None or conservative["margin"] < min_conservative_margin
    ):
        warnings.append("经济性评分较高，但保守净利率未达标，两者冲突")
    if risk_penalty >= 13 and gate_status == "PASS":
        warnings.append("剩余风险严重，但 Gate 被标记为 PASS")
    if rates["ad_spend_rate"] == 0:
        warnings.append("广告率为 0，请确认是否为有意设置")
    if rates["returns_allowance_rate"] == 0:
        warnings.append("退货准备率为 0，请确认是否为有意设置")

    monthly_units = optional["monthly_units"]
    initial_order_qty = optional["initial_order_qty"]
    launch_budget = optional["launch_budget"]
    monthly_profit = (
        float(base["profit"]) * monthly_units if monthly_units is not None else None
    )
    capital_required = None
    if initial_order_qty is not None or launch_budget is not None:
        capital_required = (
            float(base["landed_cost"]) * (initial_order_qty or 0.0) + (launch_budget or 0.0)
        )
    payback_months = None
    if capital_required is not None and monthly_profit is not None and monthly_profit > 0:
        payback_months = capital_required / monthly_profit

    result = dict(row)
    result.update(
        {
            "rank": "",
            "landed_cost": money(base["landed_cost"]),
            "referral_fee": money(base["referral_fee"]),
            "returns_allowance": money(base["returns_allowance"]),
            "ad_spend": money(base["ad_spend"]),
            "discount_cost": money(base["discount_cost"]),
            "base_profit": money(base["profit"]),
            "base_margin": ratio(base["margin"]),
            "base_roi": ratio(base["roi"]),
            "break_even_ad_rate": ratio(base["break_even_ad_rate"]),
            "monthly_profit": money(monthly_profit),
            "capital_required": money(capital_required),
            "payback_months": ratio(payback_months),
            "conservative_profit": money(conservative["profit"]),
            "conservative_margin": ratio(conservative["margin"]),
            "conservative_roi": ratio(conservative["roi"]),
            "weighted_base_score": score_text(weighted_base_score),
            "final_score": score_text(final_score),
            "preliminary_decision": decision,
            "decision_reason": reason,
            "validation_warnings": "; ".join(warnings),
        }
    )
    return result


def validate_headers(fieldnames: list[str] | None) -> list[str]:
    if not fieldnames:
        raise RowError("CSV 缺少表头")
    required = (
        IDENTITY_FIELDS
        + MONEY_FIELDS
        + RATE_FIELDS
        + OPTIONAL_NUMBER_FIELDS
        + list(SCORE_WEIGHTS)
        + OTHER_REQUIRED_FIELDS
    )
    missing = [field for field in required if field not in fieldnames]
    if missing:
        raise RowError("CSV 缺少必填字段：" + ", ".join(missing))
    duplicates = sorted({field for field in fieldnames if fieldnames.count(field) > 1})
    if duplicates:
        raise RowError("CSV 存在重复字段：" + ", ".join(duplicates))
    return fieldnames


def read_and_analyze(args: argparse.Namespace) -> tuple[list[str], list[dict[str, str]]]:
    if not args.input_csv.is_file():
        raise RowError(f"输入文件不存在：{args.input_csv}")

    with args.input_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = validate_headers(reader.fieldnames)
        results: list[dict[str, str]] = []
        errors: list[str] = []
        seen_ids: set[str] = set()
        for row_number, row in enumerate(reader, start=2):
            if not any(clean(value) for value in row.values()):
                continue
            try:
                candidate_id = required_text(row, "candidate_id")
                if candidate_id in seen_ids:
                    raise RowError(f"candidate_id 重复：{candidate_id!r}")
                seen_ids.add(candidate_id)
                results.append(
                    analyze_row(
                        row,
                        price_drop=args.price_drop,
                        cost_increase=args.cost_increase,
                        ad_rate_increase=args.ad_rate_increase,
                        min_conservative_margin=args.min_conservative_margin,
                    )
                )
            except RowError as exc:
                errors.append(f"row {row_number}: {exc}")

    if errors:
        raise RowError("输入校验失败：\n- " + "\n- ".join(errors))
    if not results:
        raise RowError("CSV 中没有候选品数据行")

    decision_order = {"VALIDATE": 0, "TEST": 1, "WATCH": 2, "HOLD": 3, "NO-GO": 4}
    results.sort(
        key=lambda row: (
            decision_order.get(row["preliminary_decision"], 99),
            -float(row["final_score"]),
            row["candidate_id"],
        )
    )
    for rank, result in enumerate(results, start=1):
        result["rank"] = str(rank)
    return fieldnames, results


def write_csv(path: Path, fieldnames: list[str], results: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    output_fields = fieldnames + [field for field in DERIVED_FIELDS if field not in fieldnames]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=output_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)


def markdown_escape(value: Any) -> str:
    return clean(value).replace("|", "\\|").replace("\n", " ")


def percent_from_ratio(value: str) -> str:
    return "—" if not clean(value) else f"{float(value) * 100:.1f}%"


def write_report(path: Path, results: list[dict[str, str]], args: argparse.Namespace) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = [
        "# Amazon 候选品机械筛选报告",
        "",
        f"生成时间：{generated_at}",
        "",
        "本报告只根据输入证据和披露公式计算，不代表销量预测、合规批准或投资保证。",
        "",
        "## 情景参数",
        "",
        f"- 保守售价下降：{args.price_drop:.1%}",
        f"- 保守固定变动成本上升：{args.cost_increase:.1%}",
        f"- 保守广告率相对上升：{args.ad_rate_increase:.1%}",
        f"- 最低保守净利率：{args.min_conservative_margin:.1%}",
        "",
        "## 排序",
        "",
        "| 排名 | 候选 | Gate | 最终分 | 基准利润 | 基准净利率 | 保守利润 | 保守净利率 | 初步决策 |",
        "|---:|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in results:
        currency = markdown_escape(row.get("currency"))
        lines.append(
            "| {rank} | {name} | {gate} | {score} | {currency} {base_profit} | "
            "{base_margin} | {currency} {conservative_profit} | {conservative_margin} | {decision} |".format(
                rank=markdown_escape(row["rank"]),
                name=markdown_escape(row["product_name"]),
                gate=markdown_escape(row["gate_status"]),
                score=markdown_escape(row["final_score"]),
                currency=currency,
                base_profit=markdown_escape(row["base_profit"]),
                base_margin=percent_from_ratio(row["base_margin"]),
                conservative_profit=markdown_escape(row["conservative_profit"]),
                conservative_margin=percent_from_ratio(row["conservative_margin"]),
                decision=markdown_escape(row["preliminary_decision"]),
            )
        )

    lines.extend(["", "## 候选明细", ""])
    for row in results:
        lines.extend(
            [
                f"### {markdown_escape(row['rank'])}. {markdown_escape(row['product_name'])}",
                "",
                f"- 初步决策：`{markdown_escape(row['preliminary_decision'])}` — {markdown_escape(row['decision_reason'])}",
                f"- Gate：`{markdown_escape(row['gate_status'])}` {markdown_escape(row.get('gate_reason'))}",
                f"- 基础分 / 风险扣分 / 最终分：{markdown_escape(row['weighted_base_score'])} / {markdown_escape(row['risk_penalty'])} / {markdown_escape(row['final_score'])}",
                f"- 到岸成本 / ROI / 盈亏平衡广告率：{markdown_escape(row['currency'])} {markdown_escape(row['landed_cost'])} / {percent_from_ratio(row['base_roi'])} / {percent_from_ratio(row['break_even_ad_rate'])}",
                f"- 月利润 / 初始资金 / 回收月数：{markdown_escape(row['monthly_profit']) or '—'} / {markdown_escape(row['capital_required']) or '—'} / {markdown_escape(row['payback_months']) or '—'}",
                f"- 证据说明：{markdown_escape(row.get('evidence_notes')) or '未填写'}",
                f"- 来源：{markdown_escape(row.get('sources')) or '未填写'}",
                f"- 校验警告：{markdown_escape(row.get('validation_warnings')) or '无'}",
                "",
            ]
        )

    lines.extend(
        [
            "## 使用提醒",
            "",
            "- 先解决所有 HOLD/REJECT gate，再考虑采购或大额投放。",
            "- 对排名靠前候选复核费用、政策、供应商报价、知识产权与合规文件。",
            "- 用小样、访谈、合规预审、着陆页或小批量测试验证最大不确定性。",
            "- 若合理参数变化会反转排名，将结果视为不稳定，不要宣称明确赢家。",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    args = parse_args()
    try:
        fieldnames, results = read_and_analyze(args)
        write_csv(args.output_csv, fieldnames, results)
        write_report(args.output_report, results, args)
    except (OSError, RowError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    if not args.quiet:
        print(f"已分析 {len(results)} 个候选品")
        print(f"排序 CSV：{args.output_csv}")
        print(f"Markdown 报告：{args.output_report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
