# 三渠道独立经济性模型

## 目录

1. 使用边界
2. 渠道拆分
3. 默认情景
4. 公式与工作簿结构
5. 渠道结论
6. 证据与更新

## 1. 使用边界

目标销售渠道包含 Amazon、TikTok Shop 或独立站中的两个及以上时，禁止用“混合平台费”作为投资结论。为每个产品建立 `渠道 × 情景` 矩阵；默认三个渠道、保守/基准/乐观三个情景，共 9 行。混合费率只能用于已经确定渠道销售占比后的组合预算，并单列权重与敏感性。

同一渠道内也要分开记录平台/支付费用、获客费用、履约费用、退货损失和其他变动成本。不得把广告、达人佣金、FBA/FBT、3PL 或退款管理费塞进“平台费”。

## 2. 渠道拆分

### Amazon

- `platform_fee_rate`：按站点和类目核验推荐费；Amazon US 小家电以 Home & Kitchen/Small Appliances 适用类目为准。用户未提供更准确类目时，可用 15% 做规划假设并明确标为 ASSUMPTION。
- `acquisition_rate`：广告费占销售额。用户未另行指定时使用 15%–20%，基准 17.5%。
- `fulfillment_cost`：FBA 或 FBM 单件履约，按包装尺寸、计费重量和时间有效的费卡单独估算。
- 单列仓储、入库配置、退货处理、促销/Vine、账户月费摊销等适用项目；小批验证阶段不能默认为零。

### TikTok Shop

- `platform_fee_rate`：按国家、类目和当期政策核验推荐费；TikTok Shop US 多数普通类目可暂以 6% 规划，但每次研究必须复核。
- `acquisition_rate`：达人佣金、广告和内容获客的合计销售额占比。它是卖家策略变量，不是固定平台费；分别记录组成，缺数据时默认使用 15%–25%，基准 20%。
- `fulfillment_cost`：FBT、平台面单或第三方仓配单独估算，不能沿用 Amazon FBA 数字而不说明调整依据。
- 把平台补贴与卖家承担的折扣分开；退款管理费、达人样品和内容制作按适用口径单列。

### 独立站

- `platform_fee_rate`：支付网关、交易和可变应用费用。未指定技术栈时可用 3% 作支付费规划假设，不得称为固定平台佣金。
- `acquisition_rate`：付费广告/CAC 折算为销售额占比；缺少品牌自然流量数据时默认使用 25%–35%，基准 30%。自然流量贡献必须有历史证据，不能直接把获客费降为零。
- `fulfillment_cost`：3PL 拣配、包装、尾程和客服/退货处理独立估算。
- 应用订阅、网站固定成本、支付拒付和客服固定成本单列；达到销量后再做单件摊销。

## 3. 默认情景

以下只是缺少用户历史数据时的规划起点，使用前要按目标国家、类目、尺寸重量、客单价和团队投放能力更新：

| 渠道 | 保守获客率 | 基准获客率 | 乐观获客率 | 平台/支付费规划值 | 默认附加风险 |
|---|---:|---:|---:|---:|---|
| Amazon US | 20% | 17.5% | 15% | 15% | FBA、仓储、退货与促销分开 |
| TikTok Shop US | 25% | 20% | 15% | 6% | 在产品退货率上增加内容冲动购压力，直至实测替换 |
| 独立站 | 35% | 30% | 25% | 3% | 3PL、拒付、客服和应用/支付成本分开 |

产品售价、到岸成本和基础退货率仍按产品自身的保守/基准/乐观证据区间变化。渠道费率不得取代产品级情景。

## 4. 公式与工作簿结构

~~~text
landed_cost = exw_unit_cost + packaging_prep + domestic_freight
              + international_freight + duty_tax

platform_fee = selling_price * platform_fee_rate
acquisition_cost = selling_price * acquisition_rate
returns_allowance = selling_price * returns_rate
other_variable_cost = selling_price * other_variable_rate + other_variable_fixed

net_profit = selling_price - landed_cost - platform_fee - acquisition_cost
             - fulfillment_cost - returns_allowance - other_variable_cost

net_margin = net_profit / selling_price
ROI_on_landed_cost = net_profit / landed_cost

max_landed_cost_at_target_margin = selling_price * (1 - target_margin
                                   - platform_fee_rate - acquisition_rate
                                   - returns_rate - other_variable_rate)
                                   - fulfillment_cost - other_variable_fixed
~~~

工作簿至少包含：

1. `假设与权重`：三渠道费率、获客率、履约口径、退货/其他成本和来源；
2. `渠道情景经济性`：每个产品 9 行，所有派生值用公式；
3. `渠道结论`：每个产品三个渠道的基准净利率、保守净利率、首选渠道和切换条件；
4. `校验`：售价减所有成本等于净利润、目标净利率边界、场景行数、费率来源与公式错误检查。

## 5. 渠道结论

每个产品必须给出：

- 首选首发渠道、第二渠道和暂缓渠道；
- 各渠道保守/基准/乐观净利润、净利率和到岸 ROI；
- 使渠道结论反转的广告/达人/CAC、售价、履约费、退货率或到岸成本阈值；
- 该渠道适配的内容/搜索/品牌逻辑，以及主要运营风险；
- 组合销售占比尚未确定时，不给“综合净利率”。

跨渠道最终排序优先看：硬性 Gate、首选渠道基准是否达标、保守情景是否可承受，以及第二渠道是否仍有验证价值。不得仅因为 TikTok 费率低就忽略达人佣金，也不得仅因为 Amazon 流量成熟就忽略 15% 推荐费和广告投入。

## 6. 证据与更新

平台费、履约费和政策会变化。每次完整研究都要记录官方来源、目标国家/类目、观察日期和适用条件。用户历史广告、达人、CAC、退货和履约账单优先于默认假设。缺少尺寸重量或账户后台费率时标记 HOLD，并反推最高可承受到岸成本；不得伪造精确 FBA、FBT 或 3PL 金额。
