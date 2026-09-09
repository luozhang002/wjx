from __future__ import annotations

import subprocess
from datetime import UTC, datetime

from app.config import settings
from app.connectors.codex_cli import probe_codex
from app.connectors.lingxing_gateway import LingxingGatewayClient, LingxingGatewayResult
from app.connectors.lingxing_openapi import _probe_lingxing_gateway, _valid_auth_response
from app.connectors.sellersprite_agent import (
    build_sellersprite_status,
    compact_aba_data_for_assistant,
)


def test_codex_probe_distinguishes_login_from_decision_switch(monkeypatch) -> None:
    monkeypatch.setattr("app.connectors.codex_cli._resolve_binary", lambda _: "/tmp/codex")

    def fake_run(command: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
        del timeout
        output = "codex-cli 1.2.3" if "--version" in command else "Logged in using ChatGPT"
        return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

    monkeypatch.setattr("app.connectors.codex_cli._run", fake_run)
    status = probe_codex(settings)

    assert status.status == "ready"
    assert status.reachable is True
    assert status.metadata["authenticated"] is True
    assert status.metadata["decision_enabled"] is False
    assert "自动决策执行仍保持关闭" in status.detail


def test_sellersprite_status_requires_browser_login_for_ready() -> None:
    status = build_sellersprite_status(
        {"browserBridgeConnected": True, "browserMode": "extension", "maxKeywords": 200},
        {"connected": True, "authenticated": False, "mode": "extension"},
    )
    assert status.status == "partial"
    assert status.reachable is True
    assert status.metadata["browser_connected"] is True
    assert status.metadata["browser_authenticated"] is False


def test_aba_assistant_payload_keeps_metrics_and_limits_product_details() -> None:
    data = {
        "product_coverage": {"keywords_with_products": 8},
        "keywords": [
            {
                "keyword": f"keyword-{index}",
                "weekly_searches": 100 - index,
                "unused_field": "omit-me",
                "top_products": [
                    {
                        "asin": f"B{index:09d}",
                        "image_url": "https://m.media-amazon.com/product.jpg",
                        "title": "Product",
                        "seller_name": "omit-me",
                    }
                ],
            }
            for index in range(8)
        ],
    }

    compact = compact_aba_data_for_assistant(data)

    assert len(compact["keywords"]) == 8
    assert compact["keywords"][0]["weekly_searches"] == 100
    assert "unused_field" not in compact["keywords"][0]
    assert compact["keywords"][0]["top_products"][0] == {
        "asin": "B000000000",
        "image_url": "https://m.media-amazon.com/product.jpg",
        "title": "Product",
    }
    assert "top_products" not in compact["keywords"][6]
    assert compact["product_coverage"]["assistant_keywords_with_products"] == 6


def test_lingxing_auth_response_never_exposes_token() -> None:
    payload = {
        "code": 200,
        "data": {"access_token": "secret-token", "refresh_token": "refresh-secret"},
    }
    assert _valid_auth_response(payload) is True


def test_gateway_signature_matches_ads_canonical_protocol(monkeypatch) -> None:
    monkeypatch.setattr("app.connectors.lingxing_gateway.time.time", lambda: 1_700_000_000)
    monkeypatch.setattr("app.connectors.lingxing_gateway.secrets.token_hex", lambda _: "n" * 48)
    client = LingxingGatewayClient("43.142.238.197:3000", "test-key")

    headers = client._signed_headers(
        "POST",
        "/api/v1/invoke",
        '{"operation":"shops.list","params":{}}',
    )

    assert client.base_url == "http://43.142.238.197:3000"
    assert headers["X-Gateway-Timestamp"] == "1700000000"
    assert headers["X-Gateway-Nonce"] == "n" * 48
    assert headers["X-Gateway-Signature"] == (
        "c827df71c60ea10a9d16e8871a4f32eb05a5c5a0a60d7b878155eef072ff02de"
    )


def test_gateway_probe_verifies_catalog_and_read_only_shop_query(monkeypatch) -> None:
    calls: list[str] = []

    class FakeGatewayClient:
        def __init__(self, base_url: str, api_key: str) -> None:
            assert base_url == "http://gateway.example:3000"
            assert api_key == "private-key"

        def health(self) -> LingxingGatewayResult:
            calls.append("health")
            return LingxingGatewayResult(200, {"ok": True, "writeEnabled": True})

        def catalog(self) -> LingxingGatewayResult:
            calls.append("catalog")
            return LingxingGatewayResult(200, {"ok": True, "operations": [{"operation": "x"}]})

        def invoke(self, operation: str) -> LingxingGatewayResult:
            calls.append(operation)
            return LingxingGatewayResult(
                200,
                {"code": 0, "data": {"list": [{"sid": 1}, {"sid": 2}]}},
            )

    monkeypatch.setattr("app.connectors.lingxing_openapi.LingxingGatewayClient", FakeGatewayClient)
    status = _probe_lingxing_gateway(
        "gateway.example:3000",
        "private-key",
        perform_request=True,
        checked_at=datetime.now(UTC),
    )

    assert calls == ["health", "catalog", "shops.list"]
    assert status.status == "ready"
    assert status.reachable is True
    assert status.metadata["hmac_verified"] is True
    assert status.metadata["business_query_verified"] is True
    assert status.metadata["shop_count"] == 2
    assert "private-key" not in str(status)
