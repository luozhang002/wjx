from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .enums import AutomationLevel, LifecycleStage, Marketplace, RiskLevel


class StoreCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    marketplace: Marketplace = Marketplace.US
    timezone: str = Field(default="America/Los_Angeles", min_length=1, max_length=64)
    currency: str = Field(default="USD", min_length=3, max_length=3)

    @field_validator("name", "timezone", "currency")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.upper()


class StoreRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    marketplace: str
    timezone: str
    currency: str
    created_at: datetime


class ProductEconomicsInput(BaseModel):
    price: Decimal | None = Field(default=None, ge=0)
    landed_cost: Decimal | None = Field(default=None, ge=0)
    amazon_fees: Decimal | None = Field(default=None, ge=0)
    shipping_cost: Decimal | None = Field(default=None, ge=0)
    refund_rate: Decimal | None = Field(default=None, ge=0, le=1)
    target_margin: Decimal | None = Field(default=None, ge=-1, le=1)
    max_daily_ad_budget: Decimal | None = Field(default=None, ge=0)
    max_promotion_loss: Decimal | None = Field(default=None, ge=0)


class ProductEconomicsRead(ProductEconomicsInput):
    model_config = ConfigDict(from_attributes=True)

    updated_at: datetime


class ProductCreate(BaseModel):
    store_id: str
    asin: str = Field(pattern=r"^[A-Za-z0-9]{10}$")
    sku: str | None = Field(default=None, max_length=80)
    title: str | None = Field(default=None, max_length=500)
    lifecycle_stage: LifecycleStage = LifecycleStage.EXPLORATION
    automation_level: AutomationLevel = AutomationLevel.L0
    economics: ProductEconomicsInput | None = None

    @field_validator("asin")
    @classmethod
    def normalize_asin(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("sku", "title")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


class ProductRead(BaseModel):
    id: str
    store_id: str
    store_name: str
    marketplace: str
    asin: str
    sku: str | None
    title: str | None
    lifecycle_stage: str
    automation_level: str
    economics: ProductEconomicsRead | None
    keyword_count: int
    latest_import_at: datetime | None
    created_at: datetime


class SellerSpriteImportRead(BaseModel):
    id: str
    source: str
    row_count: int
    captured_at: datetime | None
    imported_at: datetime
    duplicate: bool


class KeywordSnapshotRead(BaseModel):
    keyword: str
    translation: str | None
    observed_at: datetime | None
    natural_rank: int | None
    ad_rank: int | None
    monthly_searches: int | None
    monthly_purchases: int | None
    purchase_rate_pct: Decimal | None
    traffic_share_pct: Decimal | None
    competing_products: int | None
    ppc_low: Decimal | None
    ppc_mid: Decimal | None
    ppc_high: Decimal | None


class DashboardSummary(BaseModel):
    stores: int
    products: int
    keywords: int
    pending_change_sets: int
    active_observations: int


class DataSourceStatus(BaseModel):
    key: str
    label: str
    status: Literal["ready", "partial", "not_configured"]
    detail: str


class DashboardAlert(BaseModel):
    severity: Literal["info", "warning", "critical"]
    title: str
    detail: str


class DashboardRead(BaseModel):
    summary: DashboardSummary
    data_sources: list[DataSourceStatus]
    alerts: list[DashboardAlert]


class LingxingMcpStatusRead(BaseModel):
    configured: bool
    reachable: bool
    server_name: str | None = None
    server_version: str | None = None
    protocol_version: str | None = None
    tool_count: int = 0
    read_tool_count: int = 0
    write_tool_count: int = 0
    authorized_shop_count: int = 0
    keyword_rank_available: bool = False
    sp_reports_available: bool = False
    writes_enabled: bool = False
    checked_at: datetime | None = None
    error: str | None = None


class ConnectorStatusRead(BaseModel):
    key: Literal["lingxing_openapi", "lingxing_mcp", "sellersprite", "codex"]
    label: str
    configured: bool
    reachable: bool
    status: Literal["ready", "partial", "not_configured"]
    detail: str
    action_label: str
    checked_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class SellerSpriteCollectRequest(BaseModel):
    asin: str = Field(pattern=r"^[A-Za-z0-9]{10}$")
    filter_preset: Literal["all", "primary", "long_tail"] = "all"
    max_keywords: int = Field(default=50, ge=1, le=200)

    @field_validator("asin")
    @classmethod
    def normalize_collection_asin(cls, value: str) -> str:
        return value.strip().upper()


class SellerSpriteCollectRead(BaseModel):
    accepted: bool
    requires_login: bool
    asin: str
    run_id: str | None = None
    message: str
    ui_url: str


class AssistantMessageRequest(BaseModel):
    message: str = Field(default="", max_length=3000)
    chat_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    attachments: list[str] = Field(default_factory=list, max_length=8)

    @field_validator("message")
    @classmethod
    def normalize_assistant_message(cls, value: str) -> str:
        return value.strip()

    @field_validator("attachments")
    @classmethod
    def validate_assistant_attachments(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("附件列表不能包含重复项")
        if any(not re.fullmatch(r"[a-f0-9]{32}", item) for item in value):
            raise ValueError("附件 ID 格式不正确")
        return value

    @model_validator(mode="after")
    def require_message_or_attachment(self) -> AssistantMessageRequest:
        if not self.message and not self.attachments:
            raise ValueError("消息或附件不能为空")
        return self


class AssistantAttachmentRead(BaseModel):
    id: str = Field(pattern=r"^[a-f0-9]{32}$")
    name: str
    size: int = Field(ge=1)
    mime_type: str
    kind: Literal["image", "pdf", "word", "spreadsheet", "text"]


class AssistantAttachmentDeleteRead(BaseModel):
    deleted: bool


class AssistantChatCloseRead(BaseModel):
    closed: bool


class ChangeActionCandidate(BaseModel):
    action_type: Literal[
        "adjust_campaign_budget",
        "adjust_keyword_bid",
        "adjust_target_bid",
        "set_entity_status",
        "add_keyword",
        "add_negative_keyword",
        "add_negative_asin",
    ]
    target_type: Literal["campaign", "ad_group", "keyword", "target", "product"]
    target_external_id: str = Field(min_length=1, max_length=160)
    before: dict[str, Any]
    after: dict[str, Any]
    reason_code: str = Field(min_length=1, max_length=80)
    evidence: dict[str, Any]
    risk_level: RiskLevel
    expected_outcome: str = Field(min_length=1)
    observation_days: list[int] = Field(default_factory=lambda: [3, 7, 14])
    rollback: dict[str, Any]


class ChangeSetCandidate(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    product_id: str
    strategy_stage: LifecycleStage
    summary: str = Field(min_length=1)
    evidence_from: datetime | None = None
    evidence_to: datetime | None = None
    attribution_mature: bool = False
    actions: list[ChangeActionCandidate] = Field(min_length=1)


class ChangeActionRead(BaseModel):
    id: str
    action_type: str
    target_type: str
    target_external_id: str
    before: dict[str, Any]
    after: dict[str, Any]
    reason_code: str
    evidence: dict[str, Any]
    risk_level: str
    expected_outcome: str
    observation_days: list[int]
    rollback: dict[str, Any]


class ChangeSetRead(BaseModel):
    id: str
    product_id: str
    product_asin: str
    schema_version: str
    status: str
    risk_level: str
    summary: str
    strategy_stage: str
    attribution_mature: bool
    created_at: datetime
    actions: list[ChangeActionRead]
