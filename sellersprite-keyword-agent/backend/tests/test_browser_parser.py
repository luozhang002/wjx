from app.browser import parse_aba_research_rows, parse_keyword_miner_rows, parse_table_rows


def test_parse_split_sellersprite_tables() -> None:
    metric = [
        "",
        "",
        "9.50%\n50,644\n转化平稳词",
        "自然搜索词\n品牌广告词",
        "自然: 55.45%\n广告: 44.55%",
        "10\n第1页, 10 / 24",
        "11\n第1页, 11 / 27",
        "",
        "2,095",
        "234,037\n7,801",
        "221",
        "36",
        "9,689\n4.14%",
        "5,439,031\n114,349",
        "2.6\n91,448",
        "372",
        "21.52%\n18.74%",
        "$0.88\n$1.12\n$1.31",
        "",
    ]

    rows = parse_table_rows(
        [{"metric": metric, "keyword": "phone stand", "translation": "手机支架"}],
        "all",
    )

    assert rows == [
        {
            "keyword": "phone stand",
            "translation": "手机支架",
            "category": "all",
            "traffic_share_pct": 9.5,
            "traffic_estimate": 50644,
            "conversion_label": "转化平稳词",
            "traffic_types": ["自然搜索词", "品牌广告词"],
            "natural_rank": 10,
            "ad_rank": 11,
            "aba_weekly_rank": 2095,
            "monthly_searches": 234037,
            "spr": 221,
            "title_density": 36,
            "monthly_purchases": 9689,
            "purchase_rate_pct": 4.14,
            "impressions": 5439031,
            "clicks": 114349,
            "supply_demand_ratio": 2.6,
            "competing_products": 91448,
            "ad_competitors": 372,
            "click_share_pct": 21.52,
            "conversion_share_pct": 18.74,
            "ppc_low": 0.88,
            "ppc_mid": 1.12,
            "ppc_high": 1.31,
        }
    ]


def test_unranked_value_becomes_none() -> None:
    metric = [""] * 19
    metric[2] = "1.0%\n100\n-"
    metric[3] = "自然搜索词"
    metric[5] = "前3页无排名"
    metric[6] = "前3页无排名"
    metric[8] = "1,000"
    metric[9] = "2,000"
    metric[10] = "5"
    metric[11] = "9"
    metric[12] = "100\n5%"
    metric[13] = "300\n20"
    metric[14] = "1.5\n1000"
    metric[15] = "20"
    metric[16] = "10%\n8%"
    metric[17] = "$1\n$2\n$3"

    row = parse_table_rows([{"metric": metric, "keyword": "desk stand"}], "long_tail")[0]

    assert row["natural_rank"] is None
    assert row["ad_rank"] is None


def test_parse_keyword_miner_table() -> None:
    metric = [""] * 17
    metric[3] = "Cell Phones & Accessories\nOffice Products"
    metric[5] = "100\n219"
    metric[6] = "234,037\n7,801"
    metric[7] = "9,689\n4.14%"
    metric[8] = "5,439,031\n114,349"
    metric[9] = "221"
    metric[10] = "36"
    metric[11] = "2.5\n93,757"
    metric[12] = "367"
    metric[13] = "20.34%\n18.24%"
    metric[14] = "$0.88\n$1.12\n$1.31"
    metric[15] = "$9.95\n71,223\n(\n4.5\n)"

    row = parse_keyword_miner_rows(
        [{"metric": metric, "keyword": "phone stand", "translation": "手机支架"}]
    )[0]

    assert row == {
        "keyword": "phone stand",
        "translation": "手机支架",
        "categories": ["Cell Phones & Accessories", "Office Products"],
        "relevance": 100,
        "aba_monthly_rank": 219,
        "monthly_searches": 234037,
        "daily_searches": 7801,
        "monthly_purchases": 9689,
        "purchase_rate_pct": 4.14,
        "impressions": 5439031,
        "clicks": 114349,
        "spr": 221,
        "title_density": 36,
        "supply_demand_ratio": 2.5,
        "competing_products": 93757,
        "ad_competitors": 367,
        "click_share_pct": 20.34,
        "conversion_share_pct": 18.24,
        "ppc_low": 0.88,
        "ppc_mid": 1.12,
        "ppc_high": 1.31,
        "market_price": 9.95,
        "market_review_count": 71223,
        "market_rating": 4.5,
    }


def test_parse_aba_research_table() -> None:
    metric = [""] * 16
    metric[4] = "554,600"
    metric[5] = "40"
    metric[6] = "上周\n4周前\n12周前\n25\n20\n102"
    metric[9] = "14,243,969\n100,438"
    metric[10] = "$0.32\n$0.42\n$0.53"
    metric[11] = "724"
    metric[12] = "50"
    metric[13] = "点击\n转化\n6.31%\n3.20%\n3.64%\n3.67%\n3.21%\n1.21%"
    metric[14] = "JANSPORT\nThe North face\nadidas"

    row = parse_aba_research_rows(
        [
            {
                "metric": metric,
                "keyword": "backpack",
                "translation": "双肩包",
                "detail": (
                    "所属类目: Clothing, Shoes & Jewelry Electronics "
                    "点击总占比:13.16% 转化总占比:8.08%"
                ),
                "topProducts": [
                    {
                        "asin": "B00ABC1234",
                        "imageUrl": "https://m.media-amazon.com/images/I/demo-1.jpg",
                        "clickRate": 0.0631,
                        "conversionRate": 0.032,
                        "detail": {
                            "asin": "B00ABC1234",
                            "title": "JANSPORT SuperBreak Backpack",
                            "brand": "JANSPORT",
                            "sellerName": "Amazon.com",
                            "sellerNation": "US",
                            "sellerType": "FBA",
                            "sellers": 4,
                            "variations": 12,
                            "availableDate": "2024-01-02",
                            "totalUnits": 3200,
                            "price": 39.99,
                            "fba": 8.5,
                            "profit": 28.4,
                            "reviews": 4812,
                            "rating": 4.7,
                            "reviewRate": 1.3,
                            "bsrRank": 120,
                            "subcategories": [{"label": "Casual Daypacks", "rank": 3}],
                        },
                    },
                    {
                        "asin": "B00DEF5678",
                        "imageUrl": "https://m.media-amazon.com/images/I/demo-2.jpg",
                        "clickRate": 0.0364,
                        "conversionRate": 0.0367,
                    },
                    {
                        "asin": "B00GHI9012",
                        "imageUrl": "https://tracker.example.com/product.jpg",
                        "clickRate": 0.0321,
                        "conversionRate": 0.0121,
                    },
                ],
            }
        ]
    )[0]
    top_products = row.pop("top_products")

    assert row == {
        "keyword": "backpack",
        "translation": "双肩包",
        "weekly_searches": 554600,
        "current_rank": 40,
        "rank_1w_ago": 25,
        "rank_4w_ago": 20,
        "rank_12w_ago": 102,
        "rank_change_1w": -15,
        "rank_change_4w": -20,
        "rank_change_12w": 62,
        "impressions": 14243969,
        "clicks": 100438,
        "ppc_low": 0.32,
        "ppc_mid": 0.42,
        "ppc_high": 0.53,
        "spr": 724,
        "title_density": 50,
        "top_product_shares": [
            {"position": 1, "click_share_pct": 6.31, "conversion_share_pct": 3.2},
            {"position": 2, "click_share_pct": 3.64, "conversion_share_pct": 3.67},
            {"position": 3, "click_share_pct": 3.21, "conversion_share_pct": 1.21},
        ],
        "top_brands": ["JANSPORT", "The North face", "adidas"],
        "category_summary": "Clothing, Shoes & Jewelry Electronics",
        "click_total_share_pct": 13.16,
        "conversion_total_share_pct": 8.08,
    }
    assert top_products[0] == {
        "position": 1,
        "asin": "B00ABC1234",
        "image_url": "https://m.media-amazon.com/images/I/demo-1.jpg",
        "amazon_url": "https://www.amazon.com/dp/B00ABC1234",
        "title": "JANSPORT SuperBreak Backpack",
        "brand": "JANSPORT",
        "click_share_pct": 6.31,
        "conversion_share_pct": 3.2,
        "seller_name": "Amazon.com",
        "seller_country": "US",
        "fulfillment": "FBA",
        "seller_count": 4,
        "variation_count": 12,
        "available_date": "2024-01-02",
        "units_sold_30d": 3200,
        "price": 39.99,
        "fba_fee": 8.5,
        "gross_margin_pct": 28.4,
        "rating": 4.7,
        "review_rate_pct": 1.3,
        "review_count": 4812,
        "bsr_rank": 120,
        "subcategories": [{"label": "Casual Daypacks", "rank": 3}],
        "detail_loaded": True,
    }
    assert top_products[1]["asin"] == "B00DEF5678"
    assert top_products[1]["detail_loaded"] is False
    assert top_products[2]["image_url"] is None
