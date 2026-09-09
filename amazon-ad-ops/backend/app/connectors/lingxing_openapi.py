from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Any, Literal

import httpx

from ..config import Settings, settings
from ..domain.schemas import ConnectorStatusRead
from .lingxing_gateway import LingxingGatewayClient, LingxingGatewayError, normalize_gateway_url


def _valid_auth_response(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    try:
        code = int(payload.get("code", 0))
    except (TypeError, ValueError):
        return False
    if code != 200:
        return False
    data = payload.get("data")
    return isinstance(data, dict) and bool(data.get("access_token"))


def _find_shop_rows(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        if value and all(isinstance(item, dict) for item in value):
            rows = [item for item in value if item.get("sid") not in (None, "")]
            if rows:
                return rows
        for item in value:
            found = _find_shop_rows(item)
            if found:
                return found
    if isinstance(value, dict):
        for item in value.values():
            found = _find_shop_rows(item)
            if found:
                return found
    return []


def _gateway_status(
    *,
    configured: bool,
    reachable: bool,
    status: Literal["ready", "partial", "not_configured"],
    detail: str,
    checked_at: datetime,
    action_label: str,
    metadata: dict[str, Any],
    error: str | None = None,
) -> ConnectorStatusRead:
    return ConnectorStatusRead(
        key="lingxing_openapi",
        label="领星 OpenAPI",
        configured=configured,
        reachable=reachable,
        status=status,
        detail=detail,
        action_label=action_label,
        checked_at=checked_at,
        metadata={"connection_mode": "gateway", **metadata},
        error=error,
    )


def _probe_lingxing_gateway(
    gateway_url: str,
    gateway_key: str,
    *,
    perform_request: bool,
    checked_at: datetime,
) -> ConnectorStatusRead:
    try:
        normalized_url = normalize_gateway_url(gateway_url)
    except LingxingGatewayError as exc:
        return _gateway_status(
            configured=True,
            reachable=False,
            status="partial",
            detail="领星 OpenAPI 网关地址无效",
            action_label="重新检测",
            checked_at=checked_at,
            metadata={"gateway_configured": True},
            error=str(exc),
        )

    transport_secure = normalized_url.startswith("https://")
    base_metadata = {
        "gateway_configured": True,
        "gateway_url": normalized_url,
        "transport_secure": transport_secure,
        "credentials_exposed": False,
    }
    if not perform_request:
        return _gateway_status(
            configured=True,
            reachable=False,
            status="partial",
            detail="网关已配置，点击检测验证签名和店铺查询接口",
            action_label="检测连接",
            checked_at=checked_at,
            metadata=base_metadata,
        )

    client = LingxingGatewayClient(normalized_url, gateway_key)
    try:
        health = client.health()
        if health.status_code != 200 or health.payload.get("ok") is not True:
            return _gateway_status(
                configured=True,
                reachable=False,
                status="partial",
                detail="网关地址已响应，但健康检查未通过",
                action_label="重新检测",
                checked_at=checked_at,
                metadata={**base_metadata, "health_http_status": health.status_code},
                error=str(health.payload.get("message") or "网关健康检查失败")[:200],
            )

        catalog = client.catalog()
        if catalog.status_code != 200 or catalog.payload.get("ok") is not True:
            return _gateway_status(
                configured=True,
                reachable=True,
                status="partial",
                detail="网关可达，但 Key 或 HMAC 签名验证未通过",
                action_label="重新检测",
                checked_at=checked_at,
                metadata={**base_metadata, "catalog_http_status": catalog.status_code},
                error=str(catalog.payload.get("message") or "网关鉴权失败")[:200],
            )

        operations = catalog.payload.get("operations")
        operation_count = len(operations) if isinstance(operations, list) else 0
        shops = client.invoke("shops.list")
        if shops.status_code != 200 or shops.payload.get("ok") is False:
            return _gateway_status(
                configured=True,
                reachable=True,
                status="partial",
                detail="网关签名验证成功，但店铺查询接口失败",
                action_label="重新检测",
                checked_at=checked_at,
                metadata={
                    **base_metadata,
                    "hmac_verified": True,
                    "operation_count": operation_count,
                    "business_query_http_status": shops.status_code,
                },
                error=str(shops.payload.get("message") or "店铺查询失败")[:200],
            )
    except LingxingGatewayError as exc:
        return _gateway_status(
            configured=True,
            reachable=False,
            status="partial",
            detail="领星 OpenAPI 网关不可达",
            action_label="重新检测",
            checked_at=checked_at,
            metadata=base_metadata,
            error=str(exc),
        )

    shop_rows = _find_shop_rows(shops.payload)
    security_note = "；当前为 HTTP，仅建议临时测试" if not transport_secure else ""
    return _gateway_status(
        configured=True,
        reachable=True,
        status="ready",
        detail=f"网关签名与店铺查询已通过，返回 {len(shop_rows)} 个店铺{security_note}",
        action_label="重新检测",
        checked_at=checked_at,
        metadata={
            **base_metadata,
            "hmac_verified": True,
            "business_query_verified": True,
            "probe_operation": "shops.list",
            "shop_count": len(shop_rows),
            "operation_count": operation_count,
            "gateway_write_enabled": bool(health.payload.get("writeEnabled")),
        },
    )


def probe_lingxing_openapi(
    current: Settings = settings,
    *,
    perform_request: bool = True,
) -> ConnectorStatusRead:
    checked_at = datetime.now(UTC)
    gateway_url = os.getenv("LINGXING_GATEWAY_URL", "").strip()
    gateway_key = os.getenv("LINGXING_GATEWAY_API_KEY", "").strip()
    if gateway_url or gateway_key:
        if not gateway_url or not gateway_key:
            return _gateway_status(
                configured=False,
                reachable=False,
                status="not_configured",
                detail="领星网关 URL / API Key 配置不完整",
                action_label="检测连接",
                checked_at=checked_at,
                metadata={"gateway_configured": False},
            )
        return _probe_lingxing_gateway(
            gateway_url,
            gateway_key,
            perform_request=perform_request,
            checked_at=checked_at,
        )

    app_id = os.getenv("LINGXING_APP_ID", "").strip()
    app_secret = os.getenv("LINGXING_APP_SECRET", "").strip()
    if not app_id or not app_secret:
        return ConnectorStatusRead(
            key="lingxing_openapi",
            label="领星 OpenAPI",
            configured=False,
            reachable=False,
            status="not_configured",
            detail="尚未配置 AppID / AppSecret",
            action_label="检测连接",
            checked_at=checked_at,
            metadata={"credentials_configured": False},
        )

    if not perform_request:
        return ConnectorStatusRead(
            key="lingxing_openapi",
            label="领星 OpenAPI",
            configured=True,
            reachable=False,
            status="partial",
            detail="凭证已配置，点击检测验证鉴权接口",
            action_label="检测连接",
            checked_at=checked_at,
            metadata={"credentials_configured": True},
        )

    try:
        response = httpx.post(
            f"{current.lingxing_base_url}/api/auth-server/oauth/access-token",
            data={"appId": app_id, "appSecret": app_secret},
            timeout=20,
        )
        payload = response.json()
    except (httpx.HTTPError, ValueError):
        return ConnectorStatusRead(
            key="lingxing_openapi",
            label="领星 OpenAPI",
            configured=True,
            reachable=False,
            status="partial",
            detail="OpenAPI 鉴权接口连接失败",
            action_label="重新检测",
            checked_at=checked_at,
            metadata={"credentials_configured": True},
            error="OpenAPI 鉴权接口连接失败",
        )

    if not response.is_success or not _valid_auth_response(payload):
        return ConnectorStatusRead(
            key="lingxing_openapi",
            label="领星 OpenAPI",
            configured=True,
            reachable=False,
            status="partial",
            detail="OpenAPI 已响应，但凭证验证未通过",
            action_label="重新检测",
            checked_at=checked_at,
            metadata={"credentials_configured": True, "http_status": response.status_code},
            error="请检查 AppID / AppSecret 和开放接口权限",
        )

    return ConnectorStatusRead(
        key="lingxing_openapi",
        label="领星 OpenAPI",
        configured=True,
        reachable=True,
        status="ready",
        detail="鉴权接口已返回有效 Token；业务查询检测将在店铺参数配置后启用",
        action_label="重新检测",
        checked_at=checked_at,
        metadata={
            "credentials_configured": True,
            "auth_verified": True,
            "business_query_verified": False,
        },
    )
