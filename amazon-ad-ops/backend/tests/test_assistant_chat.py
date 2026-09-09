from app.connectors.assistant_chat import (
    ASSISTANT_CODEX_CONFIG,
    ASSISTANT_SANDBOX_POLICY,
    MCP_TOOL_NAME,
    MCP_TOOL_SPEC,
    SALES_TOOL_NAME,
    SALES_TOOL_SPEC,
    SELLERSPRITE_ABA_TOOL_NAME,
    SELLERSPRITE_ABA_TOOL_SPEC,
    SELLERSPRITE_MINER_TOOL_NAME,
    SELLERSPRITE_MINER_TOOL_SPEC,
    SELLERSPRITE_TOOL_NAME,
    SELLERSPRITE_TOOL_SPEC,
    _developer_instructions,
    _parse_shop_list,
    _sanitize_sales_report,
    _web_search_payload,
)


def test_assistant_exposes_only_five_read_only_tools() -> None:
    mcp_actions = MCP_TOOL_SPEC["inputSchema"]["properties"]["action"]["enum"]
    sales_schema = SALES_TOOL_SPEC["inputSchema"]
    seller_schema = SELLERSPRITE_TOOL_SPEC["inputSchema"]
    miner_schema = SELLERSPRITE_MINER_TOOL_SPEC["inputSchema"]
    aba_schema = SELLERSPRITE_ABA_TOOL_SPEC["inputSchema"]

    assert MCP_TOOL_SPEC["name"] == MCP_TOOL_NAME
    assert SALES_TOOL_SPEC["name"] == SALES_TOOL_NAME
    assert SELLERSPRITE_TOOL_SPEC["name"] == SELLERSPRITE_TOOL_NAME
    assert SELLERSPRITE_MINER_TOOL_SPEC["name"] == SELLERSPRITE_MINER_TOOL_NAME
    assert SELLERSPRITE_ABA_TOOL_SPEC["name"] == SELLERSPRITE_ABA_TOOL_NAME
    assert mcp_actions == [
        "connection_overview",
        "shop_list",
        "ranking_watchlist",
    ]
    assert set(sales_schema["required"]) == {"start_date", "end_date", "currency_type"}
    assert sales_schema["properties"]["shop_names"]["maxItems"] == 20
    assert sales_schema["additionalProperties"] is False
    assert seller_schema["properties"]["max_keywords"]["maximum"] == 50
    assert set(seller_schema["properties"]) == {"asin", "max_keywords"}
    assert seller_schema["additionalProperties"] is False
    assert miner_schema["properties"]["max_keywords"]["maximum"] == 50
    assert set(miner_schema["properties"]) == {"keyword", "max_keywords"}
    assert miner_schema["additionalProperties"] is False
    assert aba_schema["properties"]["query_type"]["enum"] == ["keyword", "asin"]
    assert aba_schema["properties"]["max_keywords"]["maximum"] == 50
    assert set(aba_schema["properties"]) == {"query", "query_type", "max_keywords"}
    assert set(aba_schema["required"]) == {"query", "query_type", "max_keywords"}
    assert aba_schema["additionalProperties"] is False


def test_assistant_prompt_preserves_l0_safety_boundary() -> None:
    instructions = _developer_instructions()

    assert MCP_TOOL_NAME in instructions
    assert SALES_TOOL_NAME in instructions
    assert SELLERSPRITE_TOOL_NAME in instructions
    assert SELLERSPRITE_MINER_TOOL_NAME in instructions
    assert SELLERSPRITE_ABA_TOOL_NAME in instructions
    assert "top_products" in instructions
    assert "Markdown 图片" in instructions
    assert "评分和留评率是不同指标" in instructions
    assert "通用 AI 助手" in instructions
    assert "不要为了回答通用问题强行调用工具" in instructions
    assert "必须使用 Web Search" in instructions
    assert "只限制外部工具和系统写入" in instructions
    assert "禁止调用任何其他工具" in instructions
    assert "不受信任的数据源" in instructions
    assert "L0 只读模式" in instructions


def test_parse_shop_list_supports_lingxing_markdown_text() -> None:
    shops = _parse_shop_list(
        "店铺列表（id即为其他接口的sid参数）:\n"
        "- sid: 10011, 店铺名: Demo-CA, 国家: 加拿大(CA)\n"
        "- sid: 10049, 店铺名: Demo-US, 国家: 美国(US)"
    )

    assert shops == [
        {"sid": 10011, "name": "Demo-CA", "country": "加拿大", "country_code": "CA"},
        {"sid": 10049, "name": "Demo-US", "country": "美国", "country_code": "US"},
    ]


def test_sales_report_is_reduced_to_safe_business_metrics() -> None:
    payload = {
        "data": {
            "data": {
                "total": 1,
                "total_sum": {
                    "volume": 12,
                    "amount": "120.50",
                    "net_amount": "118.00",
                    "ad_volume": 4,
                    "ad_sales_amount": "42.00",
                    "spend": "-8.40",
                    "refund_quantity": 1,
                    "refund_amount": "-9.00",
                    "return_quantity": 1,
                    "gross_profit": "24.10",
                    "gross_margin": "0.2000",
                    "currency_code": "USD",
                    "private_custom_fee": "must-not-leak",
                },
                "list": [
                    {
                        "seller_store_countries": [{"name": "Demo-US", "country": "美国"}],
                        "volume": 12,
                        "amount": "120.50",
                        "net_amount": "118.00",
                        "ad_volume": 4,
                        "ad_sales_amount": "42.00",
                        "spend": "-8.40",
                        "refund_quantity": 1,
                        "refund_amount": "-9.00",
                        "return_quantity": 1,
                        "gross_profit": "24.10",
                        "gross_margin": "0.2000",
                        "currency_code": "USD",
                        "private_custom_fee": "must-not-leak",
                    }
                ],
            }
        }
    }

    result = _sanitize_sales_report(
        payload,
        {
            "start_date": "2026-08-01",
            "end_date": "2026-08-25",
            "currency_type": "USD",
        },
    )

    assert result["totals"]["sales_quantity"] == 12
    assert result["totals"]["ad_spend"] == "8.40"
    assert result["shops"][0]["shop_names"] == ["Demo-US"]
    assert "private_custom_fee" not in str(result)


def test_assistant_disables_local_agent_tools_but_keeps_web_search() -> None:
    features = ASSISTANT_CODEX_CONFIG["features"]

    assert ASSISTANT_CODEX_CONFIG["web_search"] == "live"
    assert features["shell_tool"] is False
    assert features["unified_exec"] is False
    assert features["view_image"] is False
    assert features["plugins"] is False
    assert features["skill_search"] is False
    assert ASSISTANT_CODEX_CONFIG["agents"]["enabled"] is False
    assert ASSISTANT_SANDBOX_POLICY == {"type": "readOnly", "networkAccess": False}


def test_web_search_event_exposes_safe_source_metadata() -> None:
    event = _web_search_payload(
        {
            "action": {
                "query": "Codex App Server",
                "sources": [
                    {"title": "官方文档", "url": "https://developers.openai.com/codex/app-server"},
                    {"title": "忽略本地协议", "url": "file:///tmp/private"},
                ],
            }
        },
        "completed",
    )

    assert event["type"] == "search"
    assert event["query"] == "Codex App Server"
    assert event["sources"] == [
        {"title": "官方文档", "url": "https://developers.openai.com/codex/app-server"}
    ]


def test_assistant_api_rejects_whitespace_only_message(client) -> None:
    response = client.post("/api/assistant/messages", json={"message": "   "})

    assert response.status_code == 422


def test_assistant_api_accepts_attachment_without_text() -> None:
    from app.domain.schemas import AssistantMessageRequest

    request = AssistantMessageRequest(message="", attachments=["a" * 32])

    assert request.message == ""
    assert request.attachments == ["a" * 32]
