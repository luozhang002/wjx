from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def utc_now() -> datetime:
    return datetime.now(UTC)


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("store"))
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    marketplace: Mapped[str] = mapped_column(String(8), nullable=False, default="US")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="America/Los_Angeles")
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    products: Mapped[list[Product]] = relationship(
        back_populates="store", cascade="all, delete-orphan"
    )

    __table_args__ = (UniqueConstraint("name", "marketplace", name="uq_store_name_market"),)


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("product"))
    store_id: Mapped[str] = mapped_column(
        ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True
    )
    asin: Mapped[str] = mapped_column(String(10), nullable=False)
    sku: Mapped[str | None] = mapped_column(String(80))
    title: Mapped[str | None] = mapped_column(String(500))
    lifecycle_stage: Mapped[str] = mapped_column(String(24), nullable=False, default="exploration")
    automation_level: Mapped[str] = mapped_column(String(4), nullable=False, default="L0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    store: Mapped[Store] = relationship(back_populates="products")
    economics: Mapped[ProductEconomics | None] = relationship(
        back_populates="product", cascade="all, delete-orphan", uselist=False
    )
    imports: Mapped[list[DataImport]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    keyword_snapshots: Mapped[list[KeywordSnapshot]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    change_sets: Mapped[list[ChangeSet]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )

    __table_args__ = (UniqueConstraint("store_id", "asin", name="uq_product_store_asin"),)


class ProductEconomics(Base):
    __tablename__ = "product_economics"

    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
    )
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    landed_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    amazon_fees: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    shipping_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    refund_rate: Mapped[Decimal | None] = mapped_column(Numeric(7, 4))
    target_margin: Mapped[Decimal | None] = mapped_column(Numeric(7, 4))
    max_daily_ad_budget: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    max_promotion_loss: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    product: Mapped[Product] = relationship(back_populates="economics")


class DataImport(Base):
    __tablename__ = "data_imports"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("import"))
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source: Mapped[str] = mapped_column(String(40), nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    product: Mapped[Product] = relationship(back_populates="imports")
    keyword_snapshots: Mapped[list[KeywordSnapshot]] = relationship(
        back_populates="data_import", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("product_id", "source", "checksum", name="uq_import_checksum"),
    )


class Keyword(Base):
    __tablename__ = "keywords"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("kw"))
    marketplace: Mapped[str] = mapped_column(String(8), nullable=False)
    text: Mapped[str] = mapped_column(String(500), nullable=False)
    normalized_text: Mapped[str] = mapped_column(String(500), nullable=False)
    translation: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    snapshots: Mapped[list[KeywordSnapshot]] = relationship(back_populates="keyword")

    __table_args__ = (
        UniqueConstraint("marketplace", "normalized_text", name="uq_keyword_market_text"),
    )


class KeywordSnapshot(Base):
    __tablename__ = "keyword_snapshots"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("kws"))
    import_id: Mapped[str] = mapped_column(
        ForeignKey("data_imports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    keyword_id: Mapped[str] = mapped_column(
        ForeignKey("keywords.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source: Mapped[str] = mapped_column(String(40), nullable=False)
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    natural_rank: Mapped[int | None] = mapped_column(Integer)
    ad_rank: Mapped[int | None] = mapped_column(Integer)
    monthly_searches: Mapped[int | None] = mapped_column(Integer)
    monthly_purchases: Mapped[int | None] = mapped_column(Integer)
    purchase_rate_pct: Mapped[Decimal | None] = mapped_column(Numeric(9, 4))
    traffic_share_pct: Mapped[Decimal | None] = mapped_column(Numeric(9, 4))
    competing_products: Mapped[int | None] = mapped_column(Integer)
    ppc_low: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    ppc_mid: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    ppc_high: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    product: Mapped[Product] = relationship(back_populates="keyword_snapshots")
    keyword: Mapped[Keyword] = relationship(back_populates="snapshots")
    data_import: Mapped[DataImport] = relationship(back_populates="keyword_snapshots")

    __table_args__ = (
        UniqueConstraint("import_id", "keyword_id", name="uq_snapshot_import_keyword"),
        Index("ix_keyword_snapshots_product_observed", "product_id", "observed_at"),
    )


class ChangeSet(Base):
    __tablename__ = "change_sets"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("change"))
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    schema_version: Mapped[str] = mapped_column(String(12), nullable=False, default="1.0")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="proposed", index=True)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    evidence_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attribution_mature: Mapped[bool] = mapped_column(nullable=False, default=False)
    strategy_stage: Mapped[str] = mapped_column(String(24), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    product: Mapped[Product] = relationship(back_populates="change_sets")
    actions: Mapped[list[ChangeAction]] = relationship(
        back_populates="change_set", cascade="all, delete-orphan"
    )


class ChangeAction(Base):
    __tablename__ = "change_actions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("action"))
    change_set_id: Mapped[str] = mapped_column(
        ForeignKey("change_sets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_external_id: Mapped[str] = mapped_column(String(160), nullable=False)
    before_value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    after_value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    reason_code: Mapped[str] = mapped_column(String(80), nullable=False)
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)
    expected_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    observation_days: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    rollback_value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)

    change_set: Mapped[ChangeSet] = relationship(back_populates="actions")
