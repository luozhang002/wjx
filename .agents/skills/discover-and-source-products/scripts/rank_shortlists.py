#!/usr/bin/env python3
"""Rank product opportunities or suppliers from a UTF-8 CSV template."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Iterable


OPPORTUNITY_SCORE_WEIGHTS = {
    "demand_signal": 0.15,
    "trend_durability": 0.10,
    "problem_value": 0.10,
    "differentiation_headroom": 0.15,
    "economics_potential": 0.20,
    "channel_fit": 0.05,
    "sourcing_feasibility": 0.10,
    "operational_simplicity": 0.10,
    "evidence_confidence": 0.05,
}

SUPPLIER_SCORE_WEIGHTS = {
    "identity_manufacturing": 0.10,
    "scale_capacity": 0.12,
    "category_specialization": 0.12,
    "quality_compliance": 0.15,
    "rnd_customization": 0.10,
    "customer_export_evidence": 0.08,
    "industry_standing": 0.08,
    "commercial_terms": 0.08,
    "delivery_resilience": 0.07,
    "cooperation_quality": 0.05,
    "evidence_confidence": 0.05,
}

ECONOMIC_FIELDS = (
    "selling_price",
    "exw_unit_cost",
    "packaging_prep",
    "domestic_freight",
    "international_freight",
    "duty_tax",
    "channel_fee_rate",
    "fulfillment_cost",
    "marketing_rate",
    "returns_rate",
    "discount_rate",
    "other_variable_cost",
)

RATIO_FIELDS = {
    "channel_fee_rate",
    "marketing_rate",
    "returns_rate",
    "discount_rate",
}

OPPORTUNITY_OUTPUT_FIELDS = (
    "economics_status",
    "landed_cost",
    "channel_fee",
    "marketing_cost",
    "returns_allowance",
    "discount_cost",
    "net_profit",
    "gross_margin_before_channel",
    "net_margin",
    "roi_on_landed_cost",
    "weighted_base_score",
    "final_score",
    "preliminary_decision",
)

SUPPLIER_OUTPUT_FIELDS = (
    "weighted_base_score",
    "final_score",
    "preliminary_tier",
)

GATE_STATUSES = {"PASS", "HOLD", "REJECT"}


class InputError(ValueError):
    """Raised when a CSV value is missing, invalid, or contradictory."""


def display_number(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.4f}".rstrip("0").rstrip(".")


def parse_required_number(
    row: dict[str, str], field: str, row_number: int, minimum: float, maximum: float
) -> float:
    raw = (row.get(field) or "").strip()
    if not raw:
        raise InputError(f"row {row_number}: {field} is required")
    try:
        value = float(raw)
    except ValueError as exc:
        raise InputError(f"row {row_number}: {field} must be numeric, got {raw!r}") from exc
    if not minimum <= value <= maximum:
        raise InputError(
            f"row {row_number}: {field} must be between {minimum} and {maximum}, got {value}"
        )
    return value


def parse_optional_number(
    row: dict[str, str], field: str, row_number: int
) -> float | None:
    raw = (row.get(field) or "").strip()
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError as exc:
        raise InputError(f"row {row_number}: {field} must be numeric, got {raw!r}") from exc
    if value < 0:
        raise InputError(f"row {row_number}: {field} cannot be negative")
    return value


def parse_optional_ratio(
    row: dict[str, str], field: str, row_number: int
) -> float | None:
    raw = (row.get(field) or "").strip()
    if not raw:
        return None
    is_percent = raw.endswith("%")
    number = raw[:-1].strip() if is_percent else raw
    try:
        value = float(number)
    except ValueError as exc:
        raise InputError(
            f"row {row_number}: {field} must be a decimal or percentage, got {raw!r}"
        ) from exc
    if is_percent:
        value /= 100
    if not 0 <= value <= 1:
        raise InputError(
            f"row {row_number}: {field} must be between 0 and 1, or 0% and 100%, got {raw!r}"
        )
    return value


def require_identifier(row: dict[str, str], field: str, row_number: int) -> str:
    value = (row.get(field) or "").strip()
    if not value:
        raise InputError(f"row {row_number}: {field} is required")
    return value


def parse_gate(row: dict[str, str], row_number: int) -> str:
    gate = (row.get("gate_status") or "").strip().upper()
    if gate not in GATE_STATUSES:
        raise InputError(
            f"row {row_number}: gate_status must be PASS, HOLD, or REJECT, got {gate!r}"
        )
    if gate != "PASS" and not (row.get("gate_reason") or "").strip():
        raise InputError(f"row {row_number}: gate_reason is required for {gate}")
    row["gate_status"] = gate
    return gate


def weighted_score(
    row: dict[str, str], weights: dict[str, float], row_number: int
) -> tuple[float, float, float]:
    scores = {
        field: parse_required_number(row, field, row_number, 0, 10)
        for field in weights
    }
    risk_penalty = parse_required_number(row, "risk_penalty", row_number, 0, 20)
    base_score = sum(scores[field] * weight for field, weight in weights.items()) * 10
    final_score = max(0.0, base_score - risk_penalty)
    return base_score, final_score, scores["evidence_confidence"]


def calculate_economics(
    row: dict[str, str], row_number: int
) -> dict[str, float | str | None]:
    values: dict[str, float | None] = {}
    for field in ECONOMIC_FIELDS:
        parser = parse_optional_ratio if field in RATIO_FIELDS else parse_optional_number
        values[field] = parser(row, field, row_number)

    missing = [field for field, value in values.items() if value is None]
    if missing:
        return {
            "economics_status": "INCOMPLETE: " + " | ".join(missing),
            **{field: None for field in OPPORTUNITY_OUTPUT_FIELDS[1:10]},
        }

    # The None case was returned above. Casts remain explicit for type checkers and readers.
    price = float(values["selling_price"])
    exw_cost = float(values["exw_unit_cost"])
    if price <= 0:
        raise InputError(f"row {row_number}: selling_price must be greater than 0")
    if exw_cost <= 0:
        raise InputError(f"row {row_number}: exw_unit_cost must be greater than 0")

    landed_cost = sum(
        float(values[field])
        for field in (
            "exw_unit_cost",
            "packaging_prep",
            "domestic_freight",
            "international_freight",
            "duty_tax",
        )
    )
    channel_fee = price * float(values["channel_fee_rate"])
    marketing_cost = price * float(values["marketing_rate"])
    returns_allowance = price * float(values["returns_rate"])
    discount_cost = price * float(values["discount_rate"])
    net_profit = (
        price
        - landed_cost
        - channel_fee
        - float(values["fulfillment_cost"])
        - marketing_cost
        - returns_allowance
        - discount_cost
        - float(values["other_variable_cost"])
    )

    return {
        "economics_status": "COMPLETE",
        "landed_cost": landed_cost,
        "channel_fee": channel_fee,
        "marketing_cost": marketing_cost,
        "returns_allowance": returns_allowance,
        "discount_cost": discount_cost,
        "net_profit": net_profit,
        "gross_margin_before_channel": (price - landed_cost) / price,
        "net_margin": net_profit / price,
        "roi_on_landed_cost": net_profit / landed_cost,
    }


def opportunity_decision(
    gate: str,
    economics: dict[str, float | str | None],
    final_score: float,
    evidence_confidence: float,
    min_evidence_confidence: float,
) -> str:
    if gate == "REJECT":
        return "NO-GO"
    if gate == "HOLD":
        return "HOLD"
    if economics["economics_status"] != "COMPLETE":
        return "HOLD"
    if float(economics["net_profit"]) <= 0:
        return "NO-GO"
    if final_score >= 75 and evidence_confidence >= min_evidence_confidence:
        return "VALIDATE"
    if final_score >= 60:
        return "SAMPLE"
    if final_score >= 45:
        return "WATCH"
    return "NO-GO"


def supplier_tier(
    gate: str,
    final_score: float,
    evidence_confidence: float,
    min_evidence_confidence: float,
) -> str:
    if gate == "REJECT":
        return "EXCLUDE"
    if gate == "HOLD":
        return "HOLD"
    if final_score >= 80 and evidence_confidence >= min_evidence_confidence:
        return "PRIMARY_AUDIT"
    if final_score >= 65:
        return "BACKUP_AUDIT"
    if final_score >= 50:
        return "SAMPLE_ONLY"
    return "WATCH"


def process_opportunities(
    rows: list[dict[str, str]], min_evidence_confidence: float
) -> list[dict[str, str]]:
    processed: list[dict[str, str]] = []
    seen: set[str] = set()
    for row_number, row in enumerate(rows, start=2):
        candidate_id = require_identifier(row, "candidate_id", row_number)
        require_identifier(row, "product_name", row_number)
        if candidate_id in seen:
            raise InputError(f"row {row_number}: duplicate candidate_id {candidate_id!r}")
        seen.add(candidate_id)

        gate = parse_gate(row, row_number)
        base_score, final_score, evidence = weighted_score(
            row, OPPORTUNITY_SCORE_WEIGHTS, row_number
        )
        economics = calculate_economics(row, row_number)
        decision = opportunity_decision(
            gate, economics, final_score, evidence, min_evidence_confidence
        )

        for field, value in economics.items():
            row[field] = value if isinstance(value, str) else display_number(value)
        row["weighted_base_score"] = display_number(base_score)
        row["final_score"] = display_number(final_score)
        row["preliminary_decision"] = decision
        processed.append(row)

    order = {"VALIDATE": 0, "SAMPLE": 1, "WATCH": 2, "HOLD": 3, "NO-GO": 4}
    return sorted(
        processed,
        key=lambda row: (
            order[row["preliminary_decision"]],
            -float(row["final_score"]),
            row["candidate_id"],
        ),
    )


def process_suppliers(
    rows: list[dict[str, str]], min_evidence_confidence: float
) -> list[dict[str, str]]:
    processed: list[dict[str, str]] = []
    seen: set[str] = set()
    for row_number, row in enumerate(rows, start=2):
        supplier_id = require_identifier(row, "supplier_id", row_number)
        require_identifier(row, "supplier_name", row_number)
        if supplier_id in seen:
            raise InputError(f"row {row_number}: duplicate supplier_id {supplier_id!r}")
        seen.add(supplier_id)

        gate = parse_gate(row, row_number)
        base_score, final_score, evidence = weighted_score(
            row, SUPPLIER_SCORE_WEIGHTS, row_number
        )
        tier = supplier_tier(
            gate, final_score, evidence, min_evidence_confidence
        )
        row["weighted_base_score"] = display_number(base_score)
        row["final_score"] = display_number(final_score)
        row["preliminary_tier"] = tier
        processed.append(row)

    order = {
        "PRIMARY_AUDIT": 0,
        "BACKUP_AUDIT": 1,
        "SAMPLE_ONLY": 2,
        "HOLD": 3,
        "WATCH": 4,
        "EXCLUDE": 5,
    }
    return sorted(
        processed,
        key=lambda row: (
            order[row["preliminary_tier"]],
            -float(row["final_score"]),
            row["supplier_id"],
        ),
    )


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise InputError("input CSV has no header")
        rows = [dict(row) for row in reader]
    if not rows:
        raise InputError("input CSV has no data rows")
    return list(reader.fieldnames), rows


def validate_headers(
    headers: Iterable[str], required: Iterable[str], kind: str
) -> None:
    present = set(headers)
    missing = [field for field in required if field not in present]
    if missing:
        raise InputError(f"{kind} CSV is missing columns: {', '.join(missing)}")


def write_csv(
    path: Path,
    input_headers: list[str],
    output_fields: tuple[str, ...],
    rows: list[dict[str, str]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = input_headers + [field for field in output_fields if field not in input_headers]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Rank product opportunities or domestic suppliers from a CSV template."
    )
    parser.add_argument("kind", choices=("opportunities", "suppliers"))
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--min-evidence-confidence",
        type=float,
        default=7.0,
        help="minimum 0-10 confidence for the top tier (default: 7)",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if not 0 <= args.min_evidence_confidence <= 10:
        print("error: --min-evidence-confidence must be between 0 and 10", file=sys.stderr)
        return 2

    try:
        headers, rows = read_csv(args.input_csv)
        common = {"risk_penalty", "gate_status", "gate_reason"}
        if args.kind == "opportunities":
            required = {
                "candidate_id",
                "product_name",
                *OPPORTUNITY_SCORE_WEIGHTS.keys(),
                *ECONOMIC_FIELDS,
                *common,
            }
            validate_headers(headers, required, "opportunity")
            output_rows = process_opportunities(rows, args.min_evidence_confidence)
            output_fields = OPPORTUNITY_OUTPUT_FIELDS
        else:
            required = {
                "supplier_id",
                "supplier_name",
                *SUPPLIER_SCORE_WEIGHTS.keys(),
                *common,
            }
            validate_headers(headers, required, "supplier")
            output_rows = process_suppliers(rows, args.min_evidence_confidence)
            output_fields = SUPPLIER_OUTPUT_FIELDS
        write_csv(args.output, headers, output_fields, output_rows)
    except (OSError, InputError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"wrote {len(output_rows)} ranked rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
