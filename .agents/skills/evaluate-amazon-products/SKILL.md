---
name: evaluate-amazon-products
description: 使用当前市场证据、单件经济模型、竞争格局、差异化、运营约束、合规要求和知识产权风险，调研、验证、比较并排序 Amazon 产品机会。当 Codex 需要执行亚马逊选品、从零发现细分市场、筛选关键词或 ASIN、比较候选产品、估算 FBA/FBM 利润、分析评论与竞品、评估上新风险，或为任意 Amazon 站点生成 go/no-go 选品报告时使用。
---

# 亚马逊产品机会评估

## 目标

输出决策，而不是堆砌数据。明确哪个产品机会值得投入下一轮验证、哪些假设可能推翻结论，以及哪些候选必须淘汰。

把结果视为决策支持，不得当作销量保证。不得捏造销量、关键词、费用、专利、认证或供应商数据。

## 执行原则

1. 在报告顶部写明站点、履约方式、币种、研究日期和重要假设。
2. 对费用、平台政策、类目限制、认证及其他会变化的事实进行实时检索。规则优先采用 Amazon 官方和监管机构来源，不得依赖记忆中的费率。
3. 每个会影响决策的外部事实都必须附来源和观察日期。区分观察事实、第三方估算、计算结果、推断和假设。
4. 只比较口径一致的数据：同一站点、履约方式、时间范围、币种、包装数量和产品范围。
5. 先做硬性门槛，再评分。高需求不能抵消侵权、合规、安全或结构性亏损。
6. 推荐产品前必须计算单件经济模型，纳入到岸成本、Amazon 费用、广告、促销、退货准备金及其他相关变动成本。
7. 当决策依赖不确定估算时，展示保守、基准和乐观情景，并标出盈亏平衡售价、盈亏平衡广告率和最敏感变量。说明广告率分母是总销售额（TACoS）还是广告归因销售额（ACoS）。
8. 优先建议低成本验证实验，不得轻率宣称可以直接上新。使用 VALIDATE、TEST、WATCH、HOLD 或 NO-GO；只有供应商、合规和经济性证据得到验证后，才可提出正式上新建议。

## 建立选品需求

只询问会实质改变分析结果的缺失信息，最多覆盖：

- 目标站点和 FBA/FBM 模式；
- 商业模式、采购地区和可用资金；
- 目标售价、利润率、ROI 或月利润要求；
- 禁做类目、风险偏好和运营限制；
- 候选关键词/ASIN，以及 Seller Central 导出、Keepa、Helium 10、Jungle Scout 或供应商报价等可用数据。

如果用户要求在信息不完整时先做初筛，默认采用美国站、FBA、自有品牌和 USD，并在报告中显著标记这些默认值。不得暗中编造采购成本或销量；使用区间，或明确写为未知。

## 任务路由

- 从零发现产品：完整阅读 [references/research-workflow.md](references/research-workflow.md)，使用其中的发现漏斗。
- 单个关键词或 ASIN：执行快速筛选，包括证据台账、硬性门槛、单件经济模型、机会评分和下一步实验。
- 多个候选：复制 [assets/candidate-input.csv](assets/candidate-input.csv)，填写后运行排序脚本。
- 完整投资备忘录：同时复制 [assets/research-report-template.md](assets/research-report-template.md)。
- 需要评分锚点、硬性门槛或决策区间：阅读 [references/scoring-and-gates.md](references/scoring-and-gates.md)。
- 需要 CSV 字段和公式：阅读 [references/data-dictionary.md](references/data-dictionary.md)。

## 工作流程

### 1. 明确决策口径

把产品范围定义得足够具体，确保数据可比。记录站点、客户任务、商业模式、包装数量、材质、价格带、履约方式和决策期限。

查看候选前先定义成功标准，包括最低保守净利率、目标 ROI、初始资金上限、可接受季节性和禁止风险类型。

### 2. 建立证据台账

收集判断需求、竞争、经济性、差异化、稳定性、运营和风险所需的最低证据。遵循 [references/research-workflow.md](references/research-workflow.md)。

对每个重要观察记录：

claim | value | source | URL/file | observed_at | evidence_type | confidence | caveat

统一使用以下证据类型：

- FACT：从主要来源或第一方来源直接观察到的事实；
- ESTIMATE：模型或第三方估算；
- CALCULATION：由已披露输入和公式计算的结果；
- INFERENCE：基于多项观察得出的推断；
- ASSUMPTION：等待验证的占位假设。

来源相互冲突时，不得直接求平均而不解释原因。证据不支持精确值时应使用区间。

### 3. 应用硬性门槛

评估 [references/scoring-and-gates.md](references/scoring-and-gates.md) 中的全部门槛。每项标记为 PASS、HOLD 或 REJECT，并说明证据。

- 已确认的致命问题标记为 REJECT。
- 投资前必须验证的未决问题标记为 HOLD。
- 只有证据充分时才能标记为 PASS；没有证据不等于通过。

除非用户要求复盘，否则停止对 REJECT 候选进行详细评分。HOLD 候选可以继续评分以确定尽调优先级，但必须始终显示其阻塞状态。

### 4. 统一单件经济模型

按一个可销售单位、一个币种计算。披露税务处理方式，以及是否包含 VAT/GST。

使用：

~~~text
landed_cost = unit_cost + prep_pack + domestic_freight + international_freight
              + duty_tax + amazon_inbound

net_profit = price - landed_cost - referral_fee - fulfillment_fee - storage_fee
             - returns_allowance - ad_spend - discounts - other_variable_cost

net_margin = net_profit / price
ROI = net_profit / landed_cost
break_even_ad_rate = contribution_before_ads / price
~~~

公式与单件模型采用相同的收入分母。当 ad_spend_rate 以产品总销售额为分母时，称为盈亏平衡 TACoS；只有分母为广告归因销售额时，才能称为盈亏平衡 ACoS。不得混用。

成本未知不等于可以忽略。应把它记录为明确假设或区间，并做敏感性测试。

### 5. 评分与排序

根据 [references/scoring-and-gates.md](references/scoring-and-gates.md) 的锚点，为每个维度打 0–10 分，并引用支撑分数的证据。计算加权基础分、扣除风险分，同时独立保留 Gate 状态。

批量分析时运行：

~~~bash
python3 <skill-dir>/scripts/analyze_candidates.py \
  <working-copy-of-candidate-input.csv> \
  --output-csv ranked-candidates.csv \
  --output-report selection-report.md
~~~

脚本会计算经济性、保守情景、加权评分和机械化初步决策。脚本结果仅用于筛选；最终建议前必须与定性证据交叉核对。

### 6. 对入围产品做压力测试

至少测试：

- 售价下降；
- 到岸成本和履约费用上升；
- 广告负担上升；
- 需求或转化率下降；
- 退货率或缺陷率上升；
- 库存周转延迟或季节性需求变化。

找出使利润、现金流或决策变得不可接受的最小不利变化，并把它定义为决策边界。

### 7. 推荐下一步行动

使用以下结论之一：

- VALIDATE：值得进行供应商、样品、合规和小规模需求验证；
- TEST：有潜力，但需要一个有边界的实验消除关键不确定性；
- WATCH：暂不进入，监控明确的价格、趋势或竞争阈值；
- HOLD：被缺失证据或未解决门槛阻塞；
- NO-GO：未通过硬性门槛、经济性或机会阈值。

对每个未被淘汰的候选，写明下一步实验、预算上限、成功指标、失败阈值、负责人和截止日期。不得只写“继续研究”之类的泛泛建议。

## 输出结果

深度分析使用报告模板。简短回答可以合并章节，但必须包含：

1. 决策与置信度；
2. 站点、研究范围和假设；
3. 有证据支持的需求与竞争结论；
4. 基准和保守单件经济模型；
5. 硬性门槛状态和主要风险；
6. 评分/排序及理由；
7. 决策边界和下一步验证实验；
8. 带观察日期的来源及未解决数据缺口。

如果无法获得可靠数据，应输出数据缺口报告和采集计划，不得给出虚假排名。

## 安全使用随附资源

- 填写 assets/ 文件前先复制到工作目录，不得覆盖原始模板。
- 原始导出和采集证据必须与计算结果分开保存。
- 原始数据保留原始单位和币种，只在标准化分析中转换。
- 共享输出文件中不得包含卖家凭证、供应商机密或个人信息。
