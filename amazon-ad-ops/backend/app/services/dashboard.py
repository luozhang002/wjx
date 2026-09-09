from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..config import settings
from ..domain.models import ChangeSet, DataImport, Keyword, Product, ProductEconomics, Store
from ..domain.schemas import (
    DashboardAlert,
    DashboardRead,
    DashboardSummary,
    DataSourceStatus,
)


def build_dashboard(db: Session) -> DashboardRead:
    store_count = db.scalar(select(func.count(Store.id))) or 0
    product_count = db.scalar(select(func.count(Product.id))) or 0
    keyword_count = db.scalar(select(func.count(Keyword.id))) or 0
    pending_changes = (
        db.scalar(select(func.count(ChangeSet.id)).where(ChangeSet.status == "proposed")) or 0
    )
    seller_imports = (
        db.scalar(
            select(func.count(DataImport.id)).where(DataImport.source == "sellersprite_reverse")
        )
        or 0
    )
    missing_economics = (
        db.scalar(
            select(func.count(Product.id))
            .outerjoin(ProductEconomics)
            .where(
                or_(
                    ProductEconomics.product_id.is_(None),
                    ProductEconomics.price.is_(None),
                    ProductEconomics.landed_cost.is_(None),
                    ProductEconomics.max_daily_ad_budget.is_(None),
                )
            )
        )
        or 0
    )
    products_without_keywords = (
        db.scalar(
            select(func.count(Product.id)).where(
                ~Product.imports.any(DataImport.source == "sellersprite_reverse")
            )
        )
        or 0
    )

    data_sources = [
        DataSourceStatus(
            key="lingxing_openapi",
            label="领星 OpenAPI",
            status="partial" if settings.lingxing_configured else "not_configured",
            detail="网关已配置，等待真实接口探测"
            if settings.lingxing_gateway_configured
            else "凭证已配置，等待真实接口探测"
            if settings.lingxing_configured
            else "尚未配置 AppID / AppSecret 或网关",
        ),
        DataSourceStatus(
            key="lingxing_mcp",
            label="领星 MCP",
            status="partial" if settings.lingxing_mcp_configured else "not_configured",
            detail="Key 已配置，等待排名字段验证"
            if settings.lingxing_mcp_configured
            else "尚未配置 MCP Key",
        ),
        DataSourceStatus(
            key="sellersprite",
            label="卖家精灵采集",
            status="partial",
            detail=f"等待采集器探测；已导入 {seller_imports} 个关键词快照"
            if seller_imports
            else "等待采集器和 Chrome 登录状态探测",
        ),
        DataSourceStatus(
            key="codex",
            label="Codex 决策引擎",
            status="partial",
            detail="自动决策已启用，等待 CLI 登录探测"
            if settings.codex_configured
            else "等待 CLI 登录探测；自动决策执行独立关闭",
        ),
    ]

    alerts: list[DashboardAlert] = []
    if store_count == 0:
        alerts.append(
            DashboardAlert(
                severity="info",
                title="接入第一个试点店铺",
                detail="先录入站点、时区和币种，再添加用于验证的 ASIN。",
            )
        )
    elif product_count == 0:
        alerts.append(
            DashboardAlert(
                severity="info",
                title="添加试点 ASIN",
                detail="建议选择库存稳定且具有 60–90 天广告历史的 SP 产品。",
            )
        )
    if missing_economics:
        alerts.append(
            DashboardAlert(
                severity="warning",
                title=f"{missing_economics} 个 ASIN 缺少完整经济参数",
                detail="缺少售价、成本或预算边界时，系统不会做利润型自动决策。",
            )
        )
    if products_without_keywords:
        alerts.append(
            DashboardAlert(
                severity="warning",
                title=f"{products_without_keywords} 个 ASIN 尚无关键词快照",
                detail="可先导入卖家精灵代理生成的 raw-data.json。",
            )
        )
    if not alerts:
        alerts.append(
            DashboardAlert(
                severity="info",
                title="数据底座已就绪",
                detail="下一步验证领星广告实体和 60–90 天表现数据。",
            )
        )

    return DashboardRead(
        summary=DashboardSummary(
            stores=store_count,
            products=product_count,
            keywords=keyword_count,
            pending_change_sets=pending_changes,
            active_observations=0,
        ),
        data_sources=data_sources,
        alerts=alerts,
    )
