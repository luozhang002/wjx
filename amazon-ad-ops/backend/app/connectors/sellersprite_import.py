from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..domain.models import DataImport, Keyword, KeywordSnapshot, Product
from ..domain.schemas import KeywordSnapshotRead, SellerSpriteImportRead
from ..services.errors import ConflictError, NotFoundError, ValidationError

SOURCE = "sellersprite_reverse"


def _parse_datetime(value: Any) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _int_or_none(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(float(str(value).replace(",", "")))
    except (TypeError, ValueError):
        return None


def _decimal_or_none(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).replace(",", ""))
    except (InvalidOperation, TypeError, ValueError):
        return None


def _normalize_keyword(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().casefold())


def import_sellersprite_json(
    db: Session, *, product_id: str, content: bytes
) -> SellerSpriteImportRead:
    product = db.get(Product, product_id)
    if product is None:
        raise NotFoundError("ASIN 不存在")

    checksum = hashlib.sha256(content).hexdigest()
    existing = db.scalar(
        select(DataImport).where(
            DataImport.product_id == product_id,
            DataImport.source == SOURCE,
            DataImport.checksum == checksum,
        )
    )
    if existing is not None:
        return SellerSpriteImportRead(
            id=existing.id,
            source=existing.source,
            row_count=existing.row_count,
            captured_at=existing.captured_at,
            imported_at=existing.imported_at,
            duplicate=True,
        )

    try:
        payload = json.loads(content)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError("文件不是有效的 UTF-8 JSON") from exc
    if not isinstance(payload, dict):
        raise ValidationError("卖家精灵文件顶层必须是 JSON 对象")

    asin = str(payload.get("asin", "")).strip().upper()
    if asin != product.asin:
        raise ConflictError(f"文件 ASIN {asin or '为空'} 与当前产品 {product.asin} 不一致")
    marketplace = str(payload.get("marketplace", "US")).strip().upper()
    if marketplace != product.store.marketplace:
        raise ConflictError(f"文件站点 {marketplace} 与当前店铺 {product.store.marketplace} 不一致")
    rows = payload.get("keywords")
    if not isinstance(rows, list) or not rows:
        raise ValidationError("文件中没有可导入的 keywords 数组")

    product_payload = payload.get("product")
    if not product.title and isinstance(product_payload, dict):
        title = product_payload.get("title")
        if isinstance(title, str) and title.strip():
            product.title = title.strip()[:500]

    captured_at = _parse_datetime(payload.get("scraped_at"))
    data_import = DataImport(
        product_id=product_id,
        source=SOURCE,
        checksum=checksum,
        captured_at=captured_at,
        row_count=0,
        source_metadata={
            "filter_preset": payload.get("filter_preset"),
            "coverage": payload.get("coverage"),
            "source_url": payload.get("source_url"),
        },
    )
    db.add(data_import)
    db.flush()

    imported = 0
    seen: set[str] = set()
    for raw_row in rows:
        if not isinstance(raw_row, dict):
            continue
        keyword_text = str(raw_row.get("keyword", "")).strip()
        normalized = _normalize_keyword(keyword_text)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        keyword = db.scalar(
            select(Keyword).where(
                Keyword.marketplace == marketplace,
                Keyword.normalized_text == normalized,
            )
        )
        if keyword is None:
            keyword = Keyword(
                marketplace=marketplace,
                text=keyword_text,
                normalized_text=normalized,
                translation=(str(raw_row["translation"]).strip() or None)
                if raw_row.get("translation") is not None
                else None,
            )
            db.add(keyword)
            db.flush()
        snapshot = KeywordSnapshot(
            import_id=data_import.id,
            product_id=product_id,
            keyword_id=keyword.id,
            source=SOURCE,
            observed_at=captured_at,
            natural_rank=_int_or_none(raw_row.get("natural_rank")),
            ad_rank=_int_or_none(raw_row.get("ad_rank")),
            monthly_searches=_int_or_none(raw_row.get("monthly_searches")),
            monthly_purchases=_int_or_none(raw_row.get("monthly_purchases")),
            purchase_rate_pct=_decimal_or_none(raw_row.get("purchase_rate_pct")),
            traffic_share_pct=_decimal_or_none(raw_row.get("traffic_share_pct")),
            competing_products=_int_or_none(raw_row.get("competing_products")),
            ppc_low=_decimal_or_none(raw_row.get("ppc_low")),
            ppc_mid=_decimal_or_none(raw_row.get("ppc_mid")),
            ppc_high=_decimal_or_none(raw_row.get("ppc_high")),
            raw_payload=raw_row,
        )
        db.add(snapshot)
        imported += 1

    if imported == 0:
        db.rollback()
        raise ValidationError("文件中没有合法的关键词行")
    data_import.row_count = imported
    db.commit()
    db.refresh(data_import)
    return SellerSpriteImportRead(
        id=data_import.id,
        source=data_import.source,
        row_count=data_import.row_count,
        captured_at=data_import.captured_at,
        imported_at=data_import.imported_at,
        duplicate=False,
    )


def list_latest_keyword_snapshots(
    db: Session, *, product_id: str, limit: int = 100
) -> list[KeywordSnapshotRead]:
    product = db.get(Product, product_id)
    if product is None:
        raise NotFoundError("ASIN 不存在")
    latest_import = db.scalar(
        select(DataImport)
        .where(DataImport.product_id == product_id, DataImport.source == SOURCE)
        .order_by(DataImport.imported_at.desc())
        .limit(1)
    )
    if latest_import is None:
        return []
    snapshots = db.scalars(
        select(KeywordSnapshot)
        .where(KeywordSnapshot.import_id == latest_import.id)
        .order_by(KeywordSnapshot.traffic_share_pct.desc().nullslast())
        .limit(limit)
    ).all()
    return [
        KeywordSnapshotRead(
            keyword=item.keyword.text,
            translation=item.keyword.translation,
            observed_at=item.observed_at,
            natural_rank=item.natural_rank,
            ad_rank=item.ad_rank,
            monthly_searches=item.monthly_searches,
            monthly_purchases=item.monthly_purchases,
            purchase_rate_pct=item.purchase_rate_pct,
            traffic_share_pct=item.traffic_share_pct,
            competing_products=item.competing_products,
            ppc_low=item.ppc_low,
            ppc_mid=item.ppc_mid,
            ppc_high=item.ppc_high,
        )
        for item in snapshots
    ]
