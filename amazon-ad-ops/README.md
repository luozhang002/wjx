# 亚马逊广告智能运营系统

`amazon-ad-ops` 是从卖家精灵关键词 Demo 演进出来的正式产品工程。它用于长期管理店铺、ASIN、经济参数、关键词、广告决策、人工审批、领星执行和 3/7/14 天效果观察。

当前版本是数据底座 v0.1，默认处于 **L0 只读模式**。它不会调用领星修改广告。

## 当前已实现

- 独立 React 运营驾驶舱，端口 `5175`。
- FastAPI 产品 API，端口 `8002`。
- SQLAlchemy 持久化模型；本地默认 SQLite，可切换 PostgreSQL。
- 店铺接入：站点、时区和币种。
- ASIN 接入：SKU、生命周期、自动化等级和基础经济参数。
- 卖家精灵 `raw-data.json` 上传、ASIN/站点校验、去重和关键词快照入库。
- 数据源状态、缺失经济参数和缺少关键词的运营提示。
- 统一连接中心：每个连接器独立展示真实状态、最近检测时间和检测/采集动作。
- 领星 MCP Streamable HTTP 连接探测、工具能力统计和授权店铺计数；所有写工具保持禁用。
- Codex CLI 安装与登录状态检测；连接状态与自动决策启用开关相互独立。
- 全局 AI 助手：从系统右上角打开居中对话框，复用 Codex App Server 流式回答通用问题并分析真实业务数据。
- AI 助手支持 Web Search 过程状态、可点击来源卡片，以及经过安全过滤的 Markdown 链接、列表、表格和代码块。
- 支持图片选择、拖放、粘贴、缩略图和大图预览；支持 PDF、DOCX、XLS/XLSX 与文本类附件。
- 文档由后端白名单解析器提取和限量后再作为不受信任数据传入会话；本地 shell、文件工具、插件和技能保持关闭。
- 复用 `sellersprite-keyword-agent` 的服务、Chrome 扩展和登录态启动 ASIN 采集。
- 领星 OpenAPI 凭证检测入口；配置凭证后验证鉴权接口，不向前端返回 Token。
- 版本化、强类型 ChangeSet 和原子动作模型。
- 领星读写与排名连接器的类型边界，禁止生产代码使用任意 path/method/body 调用。
- 后端 API 测试和前端 TypeScript 构建检查。

完整产品规划见[《亚马逊广告智能运营系统：产品与技术设计报告》](../sellersprite-keyword-agent/docs/AMAZON_AD_OPS_PRODUCT_DESIGN.md)。

## 工程结构

```text
amazon-ad-ops/
├── backend/
│   ├── app/
│   │   ├── api/                  # HTTP API
│   │   ├── connectors/           # 领星、卖家精灵和排名边界
│   │   ├── domain/               # 数据模型、枚举、Schema
│   │   └── services/             # 店铺、产品、导入、驾驶舱和 ChangeSet
│   └── tests/
├── frontend/                     # React 运营控制台
├── scripts/dev.py                # 同时启动前后端
├── docker-compose.yml            # PostgreSQL / Redis
├── .env.example
└── Makefile
```

## 本地启动

要求：Python 3.12+、Node.js 20.19+。

```bash
cd amazon-ad-ops
make setup
make dev
```

打开 [http://127.0.0.1:5175](http://127.0.0.1:5175)。API 文档位于 [http://127.0.0.1:8002/docs](http://127.0.0.1:8002/docs)。

默认数据库保存在 `.data/amazon-ad-ops.db`，已被 Git 忽略。需要 PostgreSQL 时：

```bash
make infra-up
cp .env.example .env
```

然后在 `.env` 中启用示例 `AMAZON_AD_OPS_DATABASE_URL`。

### 配置领星 MCP

推荐直接引用现有 MCP JSON，不复制 URL 或 Key：

```dotenv
LINGXING_MCP_CONFIG_FILE=/absolute/path/to/lingxing_mcp.json
LINGXING_MCP_SERVER_NAME=LingXing-MCP
```

配置文件应为包含 `mcpServers`、`url` 和 `X-Mcp-Key` 的标准结构。后端只在运行时读取，配置文件、Key 和探测原始响应都不会进入 Git、数据库或前端。也可用 `LINGXING_MCP_URL` 与 `LINGXING_MCP_KEY` 直接配置。

连接状态接口：

```text
GET /api/connectors/lingxing-mcp/status
GET /api/connectors/lingxing-mcp/status?refresh=true
```

默认缓存探测结果五分钟。探测只执行 MCP 握手、工具列表和广告授权店铺查询，不调用任何广告写工具。

### 配置连接中心

连接中心通过以下接口统一读取和检测四类连接器：

```text
GET  /api/connectors/status
POST /api/connectors/{connector_key}/probe
POST /api/connectors/sellersprite/collect
POST /api/assistant/messages
POST /api/assistant/files
GET  /api/assistant/files/{attachment_id}
DELETE /api/assistant/files/{attachment_id}
POST /api/assistant/{chat_id}/close
```

Codex 使用 `codex login status` 检查本机登录状态。“AI 助手”会启动临时的 [Codex App Server](https://learn.chatgpt.com/docs/app-server) 会话，通过 NDJSON 流式返回消息；离开页面或会话空闲 30 分钟后结束进程。`AMAZON_AD_OPS_CODEX_ENABLED=false` 只关闭结构化决策执行，不再导致连接状态显示为“未配置”。

AI 助手启用 Codex 托管的 Web Search，并注册领星连接查询、领星销量汇总、卖家精灵 ASIN 反查、种子词挖掘和 ABA 数据选品五个只读业务动态工具。卖家精灵工具分别调用 Agent 的 `/api/collections/preview`、`/api/keyword-miner/preview` 与 `/api/aba-research/preview` 纯采集接口，最多读取前 50 条真实页面数据，再由当前会话完成分组、选品和投放分析，不启动嵌套的 Codex 分析。MCP URL、Key 和原始配置不会进入模型上下文。

附件单个最大 25 MB、每轮最多 8 个。图片通过受控上传目录作为视觉输入；PDF、Word、Excel 和文本文件只由后端解析为受限文本，不把任意文件路径或命令能力交给模型。上传文件在会话结束时删除，未使用的临时文件会按 TTL 清理。

卖家精灵默认复用同仓库的采集 Agent：

```dotenv
CODEX_BIN=codex
SELLERSPRITE_AGENT_URL=http://127.0.0.1:8001
SELLERSPRITE_UI_URL=http://127.0.0.1:5174
```

“采集数据”会使用当前试点 ASIN 调用采集 Agent；Chrome 尚未打开或登录时，先打开卖家精灵页面并提示用户确认登录。

领星 OpenAPI 支持两种连接方式：

- 推荐在领星 IP 白名单机器部署 `/workspace/ads` 网关，本机只配置 `LINGXING_GATEWAY_URL` 和 `LINGXING_GATEWAY_API_KEY`。检测会按 HMAC 协议依次验证健康检查、操作目录和只读 `shops.list` 店铺查询。
- 也可在本机配置 `LINGXING_APP_ID`、`LINGXING_APP_SECRET` 和可选的 `LINGXING_BASE_URL`，直接验证领星鉴权接口。

生产网关应使用 HTTPS；公网 HTTP 仅适合临时联调，因为 HMAC 只能防篡改，不能加密 API Key。

## 导入卖家精灵数据

1. 先在驾驶舱创建店铺和对应 ASIN。
2. 找到 `sellersprite-keyword-agent/outputs/<任务>/raw-data.json`。
3. 在 ASIN 行点击“导入关键词”，选择该文件。

系统会检查文件 ASIN 和站点是否与产品一致。相同文件使用 SHA-256 幂等去重，不会重复写入关键词快照。

也可以直接调用 API：

```bash
curl -F 'file=@/absolute/path/to/raw-data.json' \
  http://127.0.0.1:8002/api/products/PRODUCT_ID/imports/sellersprite
```

## 开发检查

```bash
make check
```

分别执行后端测试、Python 静态检查、前端 TypeScript 检查和生产构建。

## 安全边界

- 当前没有任何领星广告写入实现。
- `.env`、SQLite 数据、依赖和构建产物不会提交 Git。
- 领星凭证只通过环境变量配置，不进入数据库、日志或 Codex 上下文。
- AI 助手使用临时、只读沙箱与 `never` 审批策略；本地 shell、统一执行、插件、技能、浏览器、计算机操作和文件查看工具在会话配置中关闭，相同参数的业务数据工具每轮最多调用一次。
- 附件只接受格式白名单，并限制文件大小、Office 解压体积、PDF 页数、工作表/行列数和传给模型的总字符数；附件内容始终按不受信任数据处理。
- ChangeSet 只接受白名单动作类型，并要求保存旧值、新值、依据、风险、观察周期和回滚值。
- 后续接入执行层时，必须先实现审批、幂等、限额、冷却期和写后回读。

## 下一步

1. 用真实试点店铺验证领星 OpenAPI/MCP 权限、字段和限流。
2. 同步最近 60–90 天 SP 广告实体、表现和搜索词数据。
3. 补充产品利润、库存、促销与人工操作日志。
4. 建立指标、数据质量和策略快照。
5. 接入 Codex 生成结构化 ChangeSet，仍保持人工批准。
6. 最后实现领星受控写入和 3/7/14 天效果观察。
