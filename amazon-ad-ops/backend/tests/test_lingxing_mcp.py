from app.connectors.lingxing_mcp import LingxingMcpClient


def test_find_authorized_shop_list_without_exposing_values() -> None:
    shops = [
        {"profile_id": "profile-1", "alias": "shop-a"},
        {"profile_id": "profile-2", "alias": "shop-b"},
    ]
    payload = {"code": 0, "data": {"success": True, "data": shops}}

    assert LingxingMcpClient._find_shop_list(payload) == shops


def test_find_authorized_shop_list_returns_empty_for_unrelated_lists() -> None:
    payload = {"data": {"items": [{"asin": "B000000000"}]}}

    assert LingxingMcpClient._find_shop_list(payload) == []


def test_decode_tool_content_preserves_non_json_text() -> None:
    result = {
        "content": [
            {
                "type": "text",
                "text": "店铺列表:\n- sid: 10001, 店铺名: Demo-US, 国家: 美国(US)",
            }
        ]
    }

    assert LingxingMcpClient._decode_tool_content(result) == result["content"][0]["text"]
