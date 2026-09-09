# 候选品 CSV 数据字典

## 目录

1. 输入规则
2. 身份与证据字段
3. 经济性字段
4. 评分与 Gate 字段
5. 计算输出
6. 保守情景

## 1. 输入规则

每一行只填写一个定义明确的产品机会。编辑前先把 assets/candidate-input.csv 复制到工作目录。

为保持脚本兼容，CSV 字段名保留英文；产品名、证据说明和 Gate 原因可以直接填写中文。

- 文件编码使用 UTF-8 CSV。
- 数字使用小数点，不填写货币符号或千位分隔符。
- 比率字段填写小数（0.15）或百分比（15%），不得填写没有百分号的整数百分比（15）。
- 每一行只能使用一种币种。录入前转换供应商和运费报价，并在 evidence_notes 中记录汇率来源和日期。
- 除非字段明确说明，否则金额均按每个可销售单位填写。
- sources 中填写 URL 或来源/文件定位符，多个来源用 “ | ” 分隔。
- 真正未知的可选字段可以留空。必填金额字段只有在该成本确实不适用时才能填 0。

## 2. 身份与证据字段

| 字段 | 必填 | 含义 |
|---|---:|---|
| candidate_id | 是 | 稳定、简短的候选标识 |
| product_name | 是 | 定义明确的产品名称 |
| asin_or_keyword | 否 | 代表性 ASIN、关键词或关键词簇 |
| marketplace | 是 | 站点，例如 US、UK、DE 或 JP |
| fulfillment | 是 | FBA 或 FBM |
| currency | 是 | 类 ISO 币种标识，例如 USD |
| evidence_notes | 否 | 关键假设、报价日期和限制 |
| sources | 否 | URL、文件路径、ASIN 或导出标识 |

## 3. 经济性字段

| 字段 | 必填 | 单位 | 含义 |
|---|---:|---|---|
| price | 是 | 币种/件 | 按包装数量统一后的实现售价；不含另行填写的折扣准备 |
| unit_cost | 是 | 币种/件 | 供应商产品成本 |
| prep_pack | 是 | 币种/件 | 包装、标签、验货和预处理 |
| domestic_freight | 是 | 币种/件 | 产地国内运输 |
| international_freight | 是 | 币种/件 | 国际运输及分摊 |
| duty_tax | 是 | 币种/件 | 关税、不可抵扣税费、报关及进口分摊 |
| amazon_inbound | 是 | 币种/件 | 入仓配置或运输至 Amazon 的分摊成本 |
| referral_fee_rate | 是 | 小数或 % | 佣金占实现售价的比例；必须核对当前类目规则 |
| fulfillment_fee | 是 | 币种/件 | 当前 FBA 履约费，或分摊后的 FBM 履约成本 |
| storage_fee | 是 | 币种/件 | 预计仓储和超龄库存分摊 |
| returns_allowance_rate | 是 | 小数或 % | 退货、退款和销毁损耗占售价的比例 |
| ad_spend_rate | 是 | 小数或 % | 广告花费占模型收入分母的比例；通常按产品总销售额计算，即 TACoS 口径。采用其他分母时必须明确披露 |
| discount_rate | 是 | 小数或 % | 优惠券、Deal 和促销成本占售价的比例 |
| other_variable_cost | 是 | 币种/件 | 未在其他字段计入的变动成本 |
| monthly_units | 否 | 件/月 | 基准月可销售数量 |
| initial_order_qty | 否 | 件 | 首批可采购数量 |
| launch_budget | 否 | 币种 | 固定上新、素材和测试预算 |

不得使用掩盖重大不确定性的综合 Amazon 费率。佣金、履约、仓储和入仓成本必须分开记录。

## 4. 评分与 Gate 字段

| 字段 | 必填 | 范围/可选值 |
|---|---:|---|
| demand_quality | 是 | 0–10 |
| competition_accessibility | 是 | 0–10；越高表示越容易进入 |
| economics_score | 是 | 0–10 |
| differentiation | 是 | 0–10 |
| trend_stability | 是 | 0–10 |
| operations | 是 | 0–10 |
| evidence_confidence | 是 | 0–10 |
| risk_penalty | 是 | 0–20 |
| gate_status | 是 | PASS、HOLD 或 REJECT |
| gate_reason | HOLD/REJECT 时必填 | 简洁说明阻塞问题或缺失证据 |

评分依据 references/scoring-and-gates.md。不要把 competition_accessibility 的方向写反。

## 5. 计算输出

脚本会追加以下字段：

~~~text
landed_cost
referral_fee
returns_allowance
ad_spend
discount_cost
base_profit
base_margin
base_roi
break_even_ad_rate
monthly_profit
capital_required
payback_months
weighted_base_score
final_score
preliminary_decision
~~~

break_even_ad_rate 等于广告前贡献利润除以单件模型使用的收入分母。它表示单件利润降至 0 前模型可承受的最高广告占比，不是推荐目标。分母为总销售额时是盈亏平衡 TACoS，只有分母为广告归因销售额时才是盈亏平衡 ACoS。

capital_required 包含首单到岸成本和 launch_budget；除非相关成本已经录入，否则它不模拟订金、付款时间、税费可抵扣性、资金准备金或补货资金重叠。

## 6. 保守情景

脚本默认模拟：

- 实现售价下降 5%；
- 到岸成本和固定变动成本上升 10%；
- 广告率相对基准上升 25%。

脚本追加 conservative_profit、conservative_margin 和 conservative_roi。可使用以下参数覆盖默认值：

~~~bash
--price-drop 0.08 --cost-increase 0.12 --ad-rate-increase 0.30
~~~

这些是通用压力测试假设，不是市场事实。应根据价格历史、供应商/运费区间和上新广告证据替换。使用 --min-conservative-margin 设置决策底线，默认值为 0.10。
