from __future__ import annotations

import json

from fastapi.testclient import TestClient


def create_store_and_product(client: TestClient) -> tuple[dict, dict]:
    store_response = client.post(
        "/api/stores",
        json={
            "name": "美国测试店",
            "marketplace": "US",
            "timezone": "America/Los_Angeles",
            "currency": "USD",
        },
    )
    assert store_response.status_code == 201
    store = store_response.json()
    product_response = client.post(
        "/api/products",
        json={
            "store_id": store["id"],
            "asin": "B07Z82895W",
            "sku": "PILOT-001",
            "lifecycle_stage": "promotion",
            "automation_level": "L0",
            "economics": {
                "price": "9.97",
                "landed_cost": "2.50",
                "amazon_fees": "3.10",
                "max_daily_ad_budget": "30.00",
                "target_margin": "0.15",
            },
        },
    )
    assert product_response.status_code == 201
    return store, product_response.json()


def test_health_and_empty_dashboard(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["database"] == "ready"

    dashboard = client.get("/api/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["summary"] == {
        "stores": 0,
        "products": 0,
        "keywords": 0,
        "pending_change_sets": 0,
        "active_observations": 0,
    }

    mcp_status = client.get("/api/connectors/lingxing-mcp/status")
    assert mcp_status.status_code == 200
    assert mcp_status.json()["configured"] is False
    assert mcp_status.json()["writes_enabled"] is False


def test_onboard_product_and_import_sellersprite_snapshot(client: TestClient) -> None:
    _, product = create_store_and_product(client)
    payload = {
        "asin": "B07Z82895W",
        "marketplace": "US",
        "scraped_at": "2026-08-26T11:27:53+00:00",
        "filter_preset": "all",
        "coverage": {"captured": 2, "reported_total": 1655},
        "product": {"title": "LISEN Cell Phone Stand"},
        "keywords": [
            {
                "keyword": "phone stand",
                "translation": "手机支架",
                "traffic_share_pct": 5.2,
                "natural_rank": 14,
                "ad_rank": 14,
                "monthly_searches": 120000,
                "monthly_purchases": 2100,
                "purchase_rate_pct": 1.75,
                "competing_products": 80000,
                "ppc_low": 0.8,
                "ppc_mid": 1.1,
                "ppc_high": 1.5,
            },
            {
                "keyword": "phone stand for desk",
                "natural_rank": 8,
                "ad_rank": 11,
                "monthly_searches": 45000,
            },
        ],
    }
    content = json.dumps(payload).encode()
    response = client.post(
        f"/api/products/{product['id']}/imports/sellersprite",
        files={"file": ("raw-data.json", content, "application/json")},
    )
    assert response.status_code == 201
    assert response.json()["row_count"] == 2
    assert response.json()["duplicate"] is False

    duplicate = client.post(
        f"/api/products/{product['id']}/imports/sellersprite",
        files={"file": ("raw-data.json", content, "application/json")},
    )
    assert duplicate.status_code == 201
    assert duplicate.json()["duplicate"] is True

    keywords = client.get(f"/api/products/{product['id']}/keywords")
    assert keywords.status_code == 200
    assert [item["keyword"] for item in keywords.json()] == [
        "phone stand",
        "phone stand for desk",
    ]

    dashboard = client.get("/api/dashboard").json()
    assert dashboard["summary"]["stores"] == 1
    assert dashboard["summary"]["products"] == 1
    assert dashboard["summary"]["keywords"] == 2
    seller_source = next(
        item for item in dashboard["data_sources"] if item["key"] == "sellersprite"
    )
    assert seller_source["status"] == "partial"
    assert "已导入 1 个关键词快照" in seller_source["detail"]


def test_change_set_is_structured_and_defaults_to_proposed(client: TestClient) -> None:
    _, product = create_store_and_product(client)
    response = client.post(
        "/api/change-sets",
        json={
            "product_id": product["id"],
            "strategy_stage": "promotion",
            "summary": "提高高转化主推词曝光",
            "attribution_mature": True,
            "actions": [
                {
                    "action_type": "adjust_keyword_bid",
                    "target_type": "keyword",
                    "target_external_id": "kw-external-001",
                    "before": {"bid": 1.0},
                    "after": {"bid": 1.1},
                    "reason_code": "HIGH_CVR_LOW_IMPRESSIONS",
                    "evidence": {"clicks": 42, "orders": 9},
                    "risk_level": "medium",
                    "expected_outcome": "增加有效曝光",
                    "rollback": {"bid": 1.0},
                }
            ],
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "proposed"
    assert body["risk_level"] == "medium"
    assert body["actions"][0]["observation_days"] == [3, 7, 14]

    dashboard = client.get("/api/dashboard").json()
    assert dashboard["summary"]["pending_change_sets"] == 1
