from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx


class LingxingGatewayError(RuntimeError):
    pass


@dataclass(frozen=True)
class LingxingGatewayResult:
    status_code: int
    payload: dict[str, Any]


def normalize_gateway_url(value: str) -> str:
    url = value.strip().rstrip("/")
    if url and "://" not in url:
        url = f"http://{url}"
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise LingxingGatewayError("领星网关 URL 格式无效")
    return url


class LingxingGatewayClient:
    def __init__(self, base_url: str, api_key: str, timeout_seconds: float = 30) -> None:
        self.base_url = normalize_gateway_url(base_url)
        self.api_key = api_key.strip()
        self.timeout_seconds = timeout_seconds
        if not self.api_key:
            raise LingxingGatewayError("领星网关 Key 未配置")

    def _signed_headers(self, method: str, path: str, body: str) -> dict[str, str]:
        timestamp = str(int(time.time()))
        nonce = secrets.token_hex(24)
        canonical = "\n".join([timestamp, nonce, method.upper(), path, body])
        signature = hmac.new(
            self.api_key.encode("utf-8"),
            canonical.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return {
            "Authorization": f"Bearer {self.api_key}",
            "X-Gateway-Timestamp": timestamp,
            "X-Gateway-Nonce": nonce,
            "X-Gateway-Signature": signature,
        }

    def _request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        signed: bool = True,
    ) -> LingxingGatewayResult:
        body = (
            ""
            if payload is None
            else json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        )
        headers = {"Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        if signed:
            headers.update(self._signed_headers(method, path, body))
        try:
            response = httpx.request(
                method,
                f"{self.base_url}{path}",
                content=body.encode("utf-8") if payload is not None else None,
                headers=headers,
                timeout=self.timeout_seconds,
                follow_redirects=False,
            )
        except httpx.HTTPError as exc:
            raise LingxingGatewayError("领星网关网络连接失败") from exc
        try:
            decoded = response.json()
        except ValueError as exc:
            message = f"领星网关返回了非 JSON 响应（HTTP {response.status_code}）"
            raise LingxingGatewayError(message) from exc
        if not isinstance(decoded, dict):
            raise LingxingGatewayError("领星网关返回格式无效")
        return LingxingGatewayResult(response.status_code, decoded)

    def health(self) -> LingxingGatewayResult:
        return self._request("GET", "/api/v1/health", signed=False)

    def catalog(self) -> LingxingGatewayResult:
        return self._request("GET", "/api/v1/catalog")

    def invoke(
        self,
        operation: str,
        params: dict[str, Any] | None = None,
    ) -> LingxingGatewayResult:
        return self._request(
            "POST",
            "/api/v1/invoke",
            payload={"operation": operation, "params": params or {}},
        )
