---
name: sellersprite-asin-keywords
description: 使用已登录的 Chrome 卖家精灵账号，批量反查一个或多个 Amazon ASIN 的核心大词、高意向长尾词和广告参考指标，并把 Markdown、CSV 与原始数据保存到本地。适用于用户要求查询、比较或沉淀 SellerSprite ASIN 关键词以供 Amazon 广告投放参考时。
---

# 卖家精灵 ASIN 关键词

把 SellerSprite 的实时页面数据整理成可复用的本地广告关键词资料。默认使用美国站；用户指定站点、输出目录或筛选标准时，以用户要求为准。

## 输入处理

- 接受单个 ASIN、逗号/空格/换行分隔的多个 ASIN，或包含 ASIN 的 Amazon 链接。
- 提取并大写标准的 10 位 ASIN，按首次出现顺序去重。没有有效 ASIN 时才询问用户。
- 多 ASIN 使用同一站点和查询周期，除非用户明确要求分别设置。

## 数据获取

1. 先加载并遵循 `browser:control-in-app-browser`，通过 Chrome 扩展使用用户现有的 SellerSprite 登录态。不要索取、导出或保存密码、Cookie、令牌。
2. 如果 Chrome 扩展未连接或 SellerSprite 未登录，说明具体状态并让用户连接/登录；不要把公开搜索结果伪装成 SellerSprite 数据。只有用户同意时才改用公开来源。
3. 对每个 ASIN 查询关键词反查页，记录站点、查询时间、标题、卖家、价格、总流量词数、自然流量词数和广告流量词数。
4. 获取三组数据：
   - “主要流量词”筛选结果，作为核心大词候选。
   - “精准长尾词”筛选结果。
   - 未筛选结果中与产品高度相关、购买率较好但未被前两类覆盖的词，作为高意向补充词。
5. 页面表格、筛选和分页的具体处理见 [references/sellersprite-workflow.md](references/sellersprite-workflow.md)。执行浏览器操作前完整阅读该文件。

## 判断与广告建议

- 相关性优先于搜索量。根据产品标题和用途，把关键词标为 `high`、`medium` 或 `low`。
- 核心大词优先保留商品类型词；高搜索但意图宽泛的场景词单独低价测试，不当作主推精准词。
- 长尾词通常包含 3 个或更多单词，或明确表达产品、使用场景、设备和用途；SellerSprite 标签只是证据之一，不机械依赖标签。
- 推荐动作使用：`exact`、`phrase`、`low-bid-test`、`negative-review`。只有与产品明确不符时才建议否定；不自动修改 Amazon 广告。
- 建议起始竞价默认取 PPC 中位价的 80%，但不低于 PPC 低位价；四舍五入到美元小数点后两位。缺少 PPC 时留空并注明需测试。
- 对品牌词注明品牌归属。产品并非该品牌时，不把竞品品牌词混入通用精准广告组。
- 多 ASIN 时突出同时出现在至少两个 ASIN 中的交集词，并保留每个 ASIN 的独立指标，避免错误合并。

## 本地交付

1. 按 [references/report-schema.md](references/report-schema.md) 组装 UTF-8 JSON 数据。
2. 默认输出到当前工作目录下的 `sellersprite-keywords/<时间戳>_<ASIN或batch>/`；用户指定目录时使用指定目录。
3. 用 `scripts/write_keyword_report.py` 生成：
   - `report.md`：产品摘要、核心大词、高意向长尾词、低优先级词和多 ASIN 交集。
   - `keywords.csv`：全部关键词明细，使用 UTF-8 BOM，便于 Excel 打开。
   - `ad-plan.csv`：按建议动作和优先级排序的投放参考表。
   - `keyword-overlap.csv`：仅在多个 ASIN 时生成的交集词表。
   - `raw-data.json`：保留可再次加工的结构化原始数据。
4. 运行方式：

```bash
python3 scripts/write_keyword_report.py --input <data.json> --output-dir <目录>
```

5. 生成后检查文件存在、CSV 行数与去重后的关键词数一致，并向用户提供可点击的本地文件链接以及提炼后的投放建议。明确说明数据来自查询时点的 SellerSprite 页面，建议竞价不是保证值。
