# 批量排序数据说明

## 目录

1. 通用输入规则
2. 产品机会输入
3. 产品与渠道经济性
4. 产品评分和输出
5. 供应商输入
6. 供应商输出

## 1. 通用输入规则

先复制 assets 中的 CSV 到工作目录。不得把计算结果写回原始模板。

- 使用 UTF-8 CSV；每行只表示一个归一化产品机会或一个法律主体。
- ID 保持稳定、唯一、简短。公司换店铺但法律主体相同，沿用同一供应商 ID。
- 数字不填写货币符号或千位分隔符。
- 比率填写小数（`0.15`）或百分比（`15%`）；不要把 `15` 当作 15%。
- 所有成本均按一个可销售单位和同一币种填写。
- 未知经济性字段留空；只有确定不适用时才填 `0`。脚本会把经济性不完整的产品标记 HOLD。
- 评分字段必须填 0–10；风险扣分必须填 0–20。每个分数都应在 `evidence_notes` 中有依据。
- `gate_status` 填 `PASS / HOLD / REJECT`。CSV 保存汇总 Gate；详细 Gate 逐项保留在报告中。
- HOLD 或 REJECT 必须填写 `gate_reason`。
- 多个来源用 ` | ` 分隔，记录观察日期或在 `evidence_notes` 中说明。

## 2. 产品机会输入

复制 `assets/opportunity-input.csv`。

### 身份与范围

| 字段 | 含义 |
|---|---|
| candidate_id | 稳定候选 ID |
| product_name | 归一化产品机会名称 |
| track | 小家电、电动工具或玩具 |
| segment | 可比较的细分市场 |
| target_market | 目标国家/地区 |
| target_channel | 主要成交渠道 |
| currency | 单件经济性币种 |
| source_channels | 发现/验证信号来自哪些平台 |
| reference_image_urls | 外观/结构、场景/痛点参考图的原始页面链接，用 ` | ` 分隔 |
| reference_image_notes | 每张图的发布方、观察日期、图片身份与局限 |
| improvement_figure | 本次报告生成的改良图解路径；概念图必须标明非量产实拍 |

## 3. 产品与渠道经济性

全部字段可在发现早期留空；一旦宣称利润可行，就必须填完整。

| 字段 | 单位 | 含义 |
|---|---|---|
| selling_price | 币种/件 | 扣除另列折扣前的预计实现售价 |
| exw_unit_cost | 币种/件 | EXW 产品单价 |
| packaging_prep | 币种/件 | 包装、标签、验货和预处理 |
| domestic_freight | 币种/件 | 产地国内物流分摊 |
| international_freight | 币种/件 | 国际物流分摊 |
| duty_tax | 币种/件 | 关税、不可抵扣税费及报关分摊 |
| channel | 文本 | Amazon、TikTok Shop、独立站或其他实际成交渠道 |
| scenario | 文本 | 保守、基准或乐观 |
| platform_fee_rate | 小数或 % | 平台推荐费、交易费或支付费；不得包含广告/达人/CAC |
| fulfillment_cost | 币种/件 | 仓配或订单履约成本 |
| acquisition_rate | 小数或 % | 广告、达人佣金或 CAC 占同一销售收入分母比例 |
| returns_rate | 小数或 % | 退货、退款、销毁损失准备率 |
| discount_rate | 小数或 % | 优惠、折扣、Deal 成本率 |
| other_variable_cost | 币种/件 | 其他未计入的单件变动成本 |

目标包含 Amazon、TikTok Shop、独立站中的两个及以上渠道时，每个产品默认写 9 行 `渠道 × 情景`，具体规则见 `channel-economics.md`。模具、认证、测试、开发、内容和固定售后团队成本不应偷偷塞进单件 EXW；在报告中单列，并按多个销量情景摊销。

## 4. 产品评分和输出

评分字段对应 `scoring-model.md`：

`demand_signal, trend_durability, problem_value, differentiation_headroom, economics_potential, channel_fit, sourcing_feasibility, operational_simplicity, evidence_confidence`

脚本追加：

- `economics_status`：`COMPLETE` 或明确列出缺失字段；
- `landed_cost`：EXW、包装、国内/国际物流和关税之和；
- `platform_fee, acquisition_cost, returns_allowance, discount_cost`；
- `net_profit, gross_margin_before_channel, net_margin, roi_on_landed_cost`；
- `weighted_base_score, final_score, preliminary_decision`。

输出保留原始输入。`preliminary_decision` 是机械初筛，必须与 Gate 证据和敏感性分析一起解释。

## 5. 供应商输入

复制 `assets/supplier-input.csv`。

### 身份与证据

| 字段 | 含义 |
|---|---|
| supplier_id / supplier_name | 稳定 ID 与展示名称 |
| matched_candidate_ids / matched_products | 该主体匹配的候选 ID 与产品名；多个值用 ` | ` 分隔 |
| platform / store_name / profile_url | 发现平台、店铺名和具体店铺/企业页；1688 优先 |
| product_url | 对应型号或商品页面；不得只给平台搜索结果页 |
| legal_entity | 营业执照上的公司全称 |
| province_city | 注册或生产地；差异写入 notes |
| supplier_role | 制造商、工贸一体或贸易商 |
| product_scope | 与本项目相关的主营产品和工艺 |
| contact_person / contact_role | 页面公开的商务联系人与职务；没有就留空 |
| public_phone / public_email | 公开企业商务联系方式；不得写非公开私人信息 |
| chat_contact | 1688 旺旺/店铺客服入口或平台联系说明 |
| contact_status / last_contacted_at | 未联系、已询盘、已回复、已报价、已寄样及最后联系日期 |
| verified_at | 最近核验日期，建议 YYYY-MM-DD |
| evidence_notes / sources | 分数依据、矛盾、原件和来源定位符 |

### 评分字段

以下均为 0–10：

`identity_manufacturing, scale_capacity, category_specialization, quality_compliance, rnd_customization, customer_export_evidence, industry_standing, commercial_terms, delivery_resilience, cooperation_quality, evidence_confidence`

`risk_penalty` 为 0–20。供应商没有披露客户名称并不自动低分；应根据保密解释、目的市场、审核和其他可验证能力综合判断。

每个进入最终比较或深挖的产品应能从 `matched_candidate_ids` 回连到 2–3 家供应商，且至少 2 个独立法律主体。多店同主体只保留一行，把多个店铺/商品链接写入 `sources` 或证据包，不得通过复制行制造“第二供应源”。联系信息未知时留空并在报告写“未取得/需登录”，不得推测。

## 6. 供应商输出

脚本追加：

- `weighted_base_score`：按供应商权重计算的 0–100 基础分；
- `final_score`：基础分减风险扣分，不低于 0；
- `preliminary_tier`：`PRIMARY_AUDIT / BACKUP_AUDIT / SAMPLE_ONLY / HOLD / WATCH / EXCLUDE`。

等级只决定下一轮尽调优先级，不是供应商批准。统一 RFQ、样品、文件核验和适当审核仍为必需步骤。
