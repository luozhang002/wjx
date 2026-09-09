# 报告数据结构

把浏览器提取结果写成一个 JSON 对象，再交给 `scripts/write_keyword_report.py`。数值可以是数字，也可以保留 SellerSprite 的格式化字符串，例如 `"234,037"`、`"4.14%"`、`"$1.12"` 或 `"--"`。

```json
{
  "generated_at": "2026-08-21T15:30:00+08:00",
  "marketplace": "US",
  "source": "SellerSprite keyword reverse",
  "asins": [
    {
      "asin": "B07Z82895W",
      "title": "Product title",
      "seller": "Seller name",
      "price": "$9.97",
      "total_keywords": 1687,
      "natural_keywords": 1168,
      "ad_keywords": 917,
      "keywords": [
        {
          "keyword": "phone stand",
          "category": "core",
          "seller_tag": "主要流量词",
          "traffic_share": "9.42%",
          "traffic_estimate": "49,224",
          "natural_rank": "7",
          "ad_rank": "15",
          "monthly_search": "234,037",
          "monthly_purchases": "9,689",
          "purchase_rate": "4.14%",
          "ppc_low": "$0.89",
          "ppc_mid": "$1.12",
          "ppc_high": "$1.31",
          "relevance": "high",
          "ad_action": "exact",
          "notes": "核心商品类型词"
        }
      ]
    }
  ]
}
```

## 字段约束

- `category`：`core`、`long-tail`、`supplemental`、`low-priority`。
- `relevance`：`high`、`medium`、`low`。
- `ad_action`：`exact`、`phrase`、`low-bid-test`、`negative-review`。
- 同一 ASIN 内以小写、合并多余空格后的 `keyword` 去重；优先保留指标更完整的记录，并合并有价值的备注。
- 不同 ASIN 的同名词分别保留。脚本会据此生成交集词表。
- 没有数据的字段使用空字符串或 `null`，不要猜测。
