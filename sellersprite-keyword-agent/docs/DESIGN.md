# 卖家精灵关键词代理：详细设计

> 文档状态：已实现（As Built）  
> 更新日期：2026-08-24  
> 前置文档：[`ARCHITECTURE.md`](./ARCHITECTURE.md)

快速导航：[REST API](#4-rest-api) · [WebSocket 协议](#5-chrome-扩展-websocket-协议) · [Codex 交互](#6-codex-app-server-交互) · [Run 状态机](#7-run-状态机) · [页面自动化](#9-chrome-页面自动化) · [安全设计](#13-安全设计) · [测试策略](#17-测试策略)

## 1. 设计范围

本文描述当前代码已经实现的接口、状态机、消息协议、浏览器算法、数据模型、安全机制和测试策略。除“演进建议”章节外，文档内容应与代码保持一致。

## 2. 工程结构

```text
sellersprite-keyword-agent/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI 装配、REST 和 WebSocket
│   │   ├── config.py              # 环境变量和路径解析
│   │   ├── models.py              # Pydantic 请求/响应模型
│   │   ├── agent.py               # RunStore、Agent Runner、动态工具
│   │   ├── codex_client.py        # Codex App Server JSONL 客户端
│   │   ├── browser.py             # BrowserAdapter、解析器、Playwright 实现
│   │   ├── browser_bridge.py      # 扩展 RPC 桥接
│   │   ├── extension_browser.py   # Chrome 扩展浏览器适配器
│   │   └── reports.py             # Markdown / CSV / JSON 输出
│   ├── scripts/
│   │   └── dynamic_tool_smoke.py  # App Server 动态工具冒烟测试
│   └── tests/                      # 单元测试
├── chrome-extension/
│   ├── manifest.json              # Manifest V3 权限与入口
│   ├── service-worker.js           # 连接、RPC 和页面自动化
│   ├── options.html/css/js         # 扩展配置与状态页
│   └── README.md
├── frontend/
│   └── src/
│       ├── App.tsx                 # 单页任务控制台
│       └── styles.css
├── docs/
│   ├── ARCHITECTURE.md
│   └── DESIGN.md
├── scripts/dev.py                  # 同时启动后端和前端
├── .env.example
└── Makefile
```

## 3. 后端对象关系

```mermaid
classDiagram
    class Settings {
        browser_mode
        bridge_token_path
        browser_profile_dir
        browser_cdp_url
        output_dir
    }
    class KeywordAgentRunner {
        run(record)
        _handle_tool_call(...)
    }
    class RunStore {
        records
        tasks
        create(request)
        get(run_id)
        attach(run_id, task)
    }
    class CodexAppServer {
        start()
        request(method, params)
        respond(id, result)
        close()
    }
    class BrowserAdapter {
        status()
        open_login()
        scrape(...)
        close()
    }
    class ChromeExtensionSellerSpriteBrowser
    class SellerSpriteBrowser
    class ChromeExtensionBridge {
        attach(socket)
        detach(socket)
        request(action, params)
        handle_message(...)
    }

    Settings --> KeywordAgentRunner
    RunStore --> KeywordAgentRunner
    KeywordAgentRunner --> CodexAppServer
    KeywordAgentRunner --> BrowserAdapter
    BrowserAdapter <|.. ChromeExtensionSellerSpriteBrowser
    BrowserAdapter <|.. SellerSpriteBrowser
    ChromeExtensionSellerSpriteBrowser --> ChromeExtensionBridge
```

装配规则：

```text
browser_mode == extension  -> ChromeExtensionSellerSpriteBrowser
browser_mode == persistent -> SellerSpriteBrowser + launch_persistent_context
SELLERSPRITE_CDP_URL 非空   -> browser_mode 强制为 cdp
browser_mode == cdp        -> SellerSpriteBrowser + connect_over_cdp
```

## 4. REST API

API 当前只面向本机前端和扩展，不承诺公网兼容性。

| 方法 | 路径 | 用途 | 成功状态 |
| --- | --- | --- | --- |
| GET | `/api/health` | 服务、浏览器模式和能力探针 | 200 |
| GET | `/api/browser/bridge-config` | 返回扩展连接配置和 Token | 200 |
| GET | `/api/browser/status` | 检查浏览器连接及登录状态 | 200 |
| POST | `/api/browser/open` | 打开扩展专用或独立登录浏览器 | 200 / 503 |
| POST | `/api/runs` | 创建异步关键词任务 | 202 / 422 |
| GET | `/api/runs/{run_id}` | 查询任务、分析和产物 | 200 / 404 |
| POST | `/api/runs/{run_id}/review` | 提交人工同意或退回意见并续跑 | 202 / 404 / 409 / 422 |
| GET | `/artifacts/{dir}/{file}` | 下载已生成报告 | 200 / 404 |

### 4.1 健康检查

响应示例：

```json
{
  "ok": true,
  "browserMode": "extension",
  "browserBridgeConnected": false,
  "dynamicTools": true,
  "maxKeywords": 200
}
```

该接口只说明进程健康，不保证卖家精灵已登录。

### 4.2 桥接配置

响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `mode` | string | 当前浏览器模式 |
| `connected` | boolean | 是否存在已认证扩展连接 |
| `websocketUrl` | string | 固定 `ws://127.0.0.1:8001/ws/browser-bridge` |
| `token` | string | 本机随机桥接密钥，敏感字段 |
| `extensionDirectory` | string | 扩展绝对路径，用于安装引导 |

响应带 `Cache-Control: no-store`。该接口依赖回环监听和 CORS 作为边界，不是面向公网的密钥分发方案。

### 4.3 浏览器状态

```json
{
  "running": true,
  "mode": "extension",
  "authenticated": true,
  "connected": true,
  "page_url": "https://www.sellersprite.com/v3/keyword-reverse/",
  "message": "已连接日常 Chrome，并检测到卖家精灵登录态"
}
```

`authenticated` 是基于页面 DOM 的登录态启发式判断，不等同于服务端会话有效性的密码学证明。最终以查询是否成功为准。

### 4.4 创建任务

请求：

```json
{
  "asin": "B07Z82895W",
  "marketplace": "US",
  "filter_preset": "all",
  "max_keywords": 50
}
```

校验规则：

- `asin` 去除首尾空格并转大写，必须匹配 `^[A-Z0-9]{10}$`。
- `marketplace` 当前只能是 `US`。
- `filter_preset` 只能是 `all`、`primary`、`long_tail`。
- `max_keywords` 范围为 1–200，并受服务端配置二次限制。

任务创建后立即返回 `RunRecord`，实际工作由 `asyncio.create_task` 执行。

### 4.5 Run 响应

主要字段：

| 字段 | 说明 |
| --- | --- |
| `id` | 12 位任务 ID |
| `request` | 规范化后的请求 |
| `status` / `message` | 当前状态与用户提示 |
| `thread_id` / `turn_id` | 可恢复的 Codex thread 与当前 turn 标识 |
| `analysis` | 当前待确认或已确认的 Codex 中文分析 |
| `continuation` | 人工同意后，同线程下一轮生成的执行方案 |
| `revision_draft` | 退回修改时正在流式生成的替代分析 |
| `analysis_versions` | 被后续修订替换的历史分析版本 |
| `reviews` | 人工审核轮次、动作、意见和 UTC 时间 |
| `tool_result` | 结构化页面数据 |
| `artifacts` | 报告目录及文件名 |
| `error` | 失败原因 |
| `events` | 带 UTC 时间戳的状态历史 |

### 4.6 提交人工确认

请求：

```json
{
  "action": "approve",
  "comment": "首周控制预算，优先验证高购买率长尾词"
}
```

- `action=approve`：意见可以为空；立即进入 `review_approved`，后台恢复同一 Codex thread 并执行下一阶段。
- `action=revise`：必须填写意见；Codex 生成完整替代分析后重新进入 `awaiting_review`。
- 只有 `awaiting_review` 且没有活动后台任务时接受请求；重复点击或状态不匹配返回 409。
- `comment` 去除首尾空白，最长 2,000 字符。

## 5. Chrome 扩展 WebSocket 协议

### 5.1 连接约束

- 地址固定为 `ws://127.0.0.1:8001/ws/browser-bridge`。
- 后端要求请求 `Origin` 以 `chrome-extension://` 开头。
- 连接接受后 5 秒内必须发送认证首帧。
- Token 不放在 URL、Cookie 或 WebSocket 子协议中。
- 当前只允许一个活动扩展；新连接会关闭旧连接并终止旧 pending 请求。

### 5.2 状态机

```mermaid
stateDiagram-v2
    [*] --> Disconnected
    Disconnected --> Connecting: connect()
    Connecting --> Authenticating: WebSocket open
    Authenticating --> Connected: hello_ack
    Authenticating --> Backoff: close / 1008 / timeout
    Connected --> Connected: ping / pong / request / response
    Connected --> Backoff: socket close
    Backoff --> Connecting: 1s..15s exponential delay
    Backoff --> Disconnected: extension unload
```

Chrome 116+ 下，扩展每 20 秒发送 `ping`，保持 Manifest V3 Service Worker 的 WebSocket 活跃。参考 [Chrome 扩展 WebSocket 指南](https://developer.chrome.com/docs/extensions/how-to/web-platform/websockets)。

### 5.3 消息格式

认证首帧，扩展 → 后端：

```json
{
  "type": "auth",
  "token": "<local-secret>",
  "clientId": "<uuid>",
  "version": "0.1.1",
  "userAgent": "<chrome-user-agent>"
}
```

认证确认，后端 → 扩展：

```json
{
  "type": "hello_ack",
  "connected": true
}
```

RPC 请求，后端 → 扩展：

```json
{
  "type": "request",
  "id": "<uuid>",
  "action": "scrape",
  "params": {
    "asin": "B07Z82895W",
    "filterPreset": "all",
    "maxKeywords": 50
  }
}
```

RPC 成功响应，扩展 → 后端：

```json
{
  "type": "response",
  "id": "<same-uuid>",
  "ok": true,
  "result": {}
}
```

RPC 失败响应：

```json
{
  "type": "response",
  "id": "<same-uuid>",
  "ok": false,
  "result": null,
  "error": "可读错误信息"
}
```

心跳：

```json
{ "type": "ping", "at": 1787544000000 }
{ "type": "pong" }
```

### 5.4 Action 定义

| Action | 参数 | 结果 | 后端超时 |
| --- | --- | --- | ---: |
| `status` | 无 | 登录状态、页面 URL、消息 | 8 秒 |
| `open` | 无 | 标签页 ID、页面 URL | 15 秒 |
| `scrape` | ASIN、筛选、最大条数 | 原始行、商品、页数、URL | 180 秒 |

`ChromeExtensionBridge` 为每个请求创建 Future；响应 ID 匹配后完成 Future。断线、连接接管或超时会清理 Future，禁止静默悬挂。

## 6. Codex App Server 交互

### 6.1 进程模型

每个 Run 启动一个：

```bash
codex app-server --listen stdio://
```

进程通过 stdin/stdout 交换逐行 JSON，单行读取上限为 16 MiB。stderr 被转换成内部 `bridge/log` 事件。任务结束后关闭 stdin；3 秒内未退出则 terminate/kill。

### 6.2 初始化顺序

```text
initialize(capabilities.experimentalApi=true)
initialized notification
thread/start(ephemeral=false, dynamicTools=[...])
turn/start(threadId, input, effort=medium)
关闭首轮 App Server 进程
...等待人工确认...
新进程 initialize / initialized
thread/resume(threadId)
turn/start(threadId, 人工意见, effort=medium)
```

Thread 参数：

- `cwd`：工程目录。
- `sandbox`：`read-only`。
- `approvalPolicy`：`never`。
- `ephemeral`：`false`，使人工确认后可由新 App Server 进程恢复。
- `dynamicTools`：仅 `seller_sprite_reverse_keywords`。

人工确认后的 `thread/resume` 只使用原 `thread_id`。当前 CLI 会恢复 thread 中持久化的动态工具，但审核阶段提示明确禁止重新抓取，Runner 也会对该阶段出现的任何 `item/tool/call` 返回 `success=false`。退回和同意都会以新的 `turn/start` 追加用户可审计的人工意见；这不是 `turn/steer`，因为第一轮已经完成。

### 6.3 动态工具

工具名：`seller_sprite_reverse_keywords`

输入：

```json
{
  "asin": "string, 10 chars",
  "filter_preset": "all | primary | long_tail",
  "max_keywords": "integer, 1..200"
}
```

防御性参数处理：

1. 模型传入的 ASIN 与用户请求不一致时，强制改回用户 ASIN。
2. 筛选类型始终使用用户请求值。
3. 最大条数取“模型值、用户值、服务端上限”的最小值。
4. 未知工具直接返回 `success=false`。
5. 工具失败会同时记录 Run 错误并向 App Server 返回失败内容。

### 6.4 事件映射

| App Server 事件 | Run 行为 |
| --- | --- |
| `thread/started` | 记录 `thread_id` |
| `turn/started` | 记录 `turn_id`，状态变为 `agent_running` |
| `item/tool/call` | 执行浏览器动态工具 |
| `item/agentMessage/delta` | 首轮追加到 `analysis`；修订轮追加到 `revision_draft`；确认后追加到 `continuation` |
| `turn/completed` | 唤醒 Runner；失败则记录错误 |

## 7. Run 状态机

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> starting_agent
    starting_agent --> agent_running
    agent_running --> browsing: item/tool/call
    browsing --> browsing: 页面进度更新
    browsing --> analyzing: 抓取和报告完成
    analyzing --> awaiting_review: turn/completed
    awaiting_review --> revision_requested: 退回修改
    revision_requested --> revision_running
    revision_running --> awaiting_review: 修订完成
    awaiting_review --> review_approved: 同意并继续
    review_approved --> continuing
    continuing --> completed: 后续 turn/completed
    queued --> failed
    starting_agent --> failed
    agent_running --> failed
    browsing --> failed
    analyzing --> failed
    revision_requested --> failed
    revision_running --> failed
    review_approved --> failed
    continuing --> failed
    completed --> [*]
    failed --> [*]
```

`awaiting_review` 是显式人工暂停点，不占用 Codex App Server 子进程。Run 状态仍只保存在内存中，因此后端重启会丢失待确认索引；持久 Codex thread 不会随首轮子进程退出而消失。当前没有任务取消接口。

## 8. 浏览器适配器

`BrowserAdapter` 定义六个异步操作：

```python
status() -> dict
open_login() -> dict
scrape(asin, filter_preset, max_keywords, on_progress) -> dict
mine(keyword, max_keywords, on_progress) -> dict
research_aba(query, query_type, max_keywords, on_progress) -> dict
close() -> None
```

### 8.1 Extension 适配器

- `status`：桥接未连接时直接返回 `connected=false`；连接后发 `status` RPC。
- `open_login`：发 `open` RPC，再重新检查状态。
- `scrape`：持有 asyncio Lock，发 `scrape` RPC，解析 `rawRows`，按关键词去重并截断。
- `mine`：发 `mine` RPC，读取关键词挖掘页第一页最多 50 条。
- `research_aba`：发 `aba` RPC，按关键词或 ASIN 读取最新 ABA 周数据最多 50 条。
- `close`：无浏览器所有权，不关闭日常 Chrome。

### 8.2 Playwright / CDP 适配器

- persistent 模式使用 `launch_persistent_context` 和 `.browser-profile/`。
- cdp 模式使用 `connect_over_cdp` 并选择首个 BrowserContext。
- 优先复用已有 sellersprite.com 页面，否则新建页面。
- `close` 时只关闭自身拥有的上下文/连接。

## 9. Chrome 页面自动化

扩展使用 [`chrome.scripting.executeScript`](https://developer.chrome.com/docs/extensions/reference/api/scripting) 在卖家精灵页面执行小型、可序列化函数。

### 9.1 标签页所有权

1. 标签页 ID 存在 `chrome.storage.session.automationTabId`。
2. 只复用该 ID 且 URL 属于 sellersprite.com 的页面。
3. 没有有效 ID 时创建新的关键词反查标签页。
4. 不搜索、不接管用户已有的卖家精灵标签页。

### 9.2 抓取算法

```text
校验 ASIN / filter / maxKeywords
  -> 获取或创建专用标签页
  -> 导航到关键词反查固定 URL
  -> 等待页面 complete
  -> 使用原生 input value setter 写入 ASIN
  -> 触发 input/change 并点击“立即查询”
  -> 最多等待 50 秒：商品摘要出现且至少两个数据表可见
  -> 可选：重置条件，选择主要流量词或精准长尾词，开始筛选
  -> 提取当前页指标表与关键词表
  -> 若未达到上限且有下一页：点击、等待首关键词变化
  -> 返回 rawRows、product、pagesScraped、pageUrl
```

扩展端最大条数再次限制为 1–200。最大翻页数按 `ceil(maxKeywords / 50) + 1` 计算，并至少为 1。

### 9.3 页面就绪与登录判断

- 登录启发式：存在 `.asin-info` 或 `img[alt="avatar"]`。
- 查询就绪：存在 `.asin-info` 且至少两个 `table.el-table__body`。
- 页面出现文本完全等于“登录”的链接或按钮时，认为登录态失效。
- 选择器缺失、页面加载超时、查询超时和翻页超时都返回显式错误。

### 9.4 拆表合并

卖家精灵把同一逻辑行拆成同步的指标表和关键词表。扩展按行索引生成：

```json
{
  "metric": ["每个指标单元格文本"],
  "keyword": "phone stand",
  "translation": "手机支架"
}
```

Python `parse_table_rows` 要求指标数组至少 18 列，并按下表映射：

| 索引 | 字段 |
| ---: | --- |
| 2 | 流量占比、流量预估、转化标签 |
| 3 | 流量类型列表 |
| 5 | 自然排名 |
| 6 | 广告排名 |
| 8 | ABA 周排名 |
| 9 | 月搜索量 |
| 10 | SPR |
| 11 | 标题密度 |
| 12 | 月购买量、购买率 |
| 13 | 曝光量、点击量 |
| 14 | 供需比、竞品数 |
| 15 | 广告竞品数 |
| 16 | 点击集中度、转化集中度 |
| 17 | PPC 低位、中位、高位 |

数字解析规则：

- 去掉千位逗号并提取首个整数或小数。
- 百分号字段保留数值部分，例如 `9.50% -> 9.5`。
- 包含“无排名”的排名字段转为 `null`。
- 不可解析或缺失字段转为 `null`，不填充模型估算值。

## 10. 结构化工具结果

顶层字段：

```json
{
  "asin": "B07Z82895W",
  "marketplace": "US",
  "source_url": "https://www.sellersprite.com/v3/keyword-reverse/",
  "scraped_at": "UTC ISO-8601",
  "filter_preset": "all",
  "product": {},
  "coverage": {},
  "keywords": [],
  "notes": []
}
```

`coverage`：

| 字段 | 说明 |
| --- | --- |
| `captured` | 去重后实际返回条数 |
| `reported_total` | 页面报告总数，可能为 `null` |
| `pages_scraped` | 实际提取页数 |
| `complete` | 仅当总数已知且 captured ≥ total 时为 true |

关键词行包含流量、排名、搜索、购买、竞争和 PPC 指标。`captured < reported_total` 时必须视为截断样本。

## 11. 报告设计

输出目录：

```text
outputs/{ASIN}-{YYYYMMDD-HHMMSS}/
├── report.md
├── keywords.csv
├── ad-plan.csv
├── raw-data.json
├── human-reviews.json       # 首次人工操作后生成
└── reviewed-report.md       # 人工同意且后续轮次完成后生成
```

| 文件 | 内容 |
| --- | --- |
| `raw-data.json` | 完整结构化工具结果，可审计源数据 |
| `keywords.csv` | 稳定列顺序的关键词指标，UTF-8 BOM |
| `ad-plan.csv` | 关键词、匹配类型、PPC 中位建议、理由 |
| `report.md` | 商品摘要、覆盖率、月搜索量 Top 15、数据说明 |
| `human-reviews.json` | 每轮同意/退回动作、人工意见和时间，可供后续经验沉淀 |
| `reviewed-report.md` | 已确认分析、完整人工记录和 Codex 后续执行方案 |

广告匹配类型规则：

- 关键词不少于 4 个单词：`精准`。
- 否则自然排名 ≤ 30 或月购买量 ≥ 100：`词组`。
- 其他：`广泛`。

该规则是确定性演示逻辑，不应被解释为最终广告决策模型。

## 12. 并发与超时

| 位置 | 机制/超时 |
| --- | --- |
| REST 创建任务 | 每次创建独立 asyncio Task |
| Codex initialize | 30 秒 |
| thread/start | 30 秒 |
| thread/resume | 30 秒 |
| turn/start | 30 秒 |
| 等待 turn/completed | 300 秒 |
| WebSocket 首帧认证 | 5 秒 |
| 扩展 status RPC | 8 秒 |
| 扩展 open RPC | 15 秒 |
| 扩展 scrape RPC | 180 秒 |
| 页面查询结果 | 50 秒 |
| 页面加载 | 30 秒 |
| 翻页变化 | 15 秒 |
| App Server 退出宽限 | 3 秒 |

并发模型：

- Run 可以并发启动多个 Codex App Server 子进程。
- `awaiting_review` 期间不保留 App Server 子进程；每次人工操作通过同一 `thread_id` 启动新的续跑进程。
- 同一 Run 只允许一个活动任务，避免重复确认并发创建多个后续 turn。
- 单个浏览器适配器用 Lock 串行执行抓取，避免同一标签页被并发修改。
- 扩展 Service Worker 使用 Promise 队列串行处理 RPC。
- 后端只允许一个扩展连接；连接接管时旧请求立即失败。

当前没有全局任务数限制。生产化前应增加队列长度、并发上限和速率限制。

## 13. 安全设计

### 13.1 扩展权限

Manifest 权限：

```json
{
  "permissions": ["scripting", "storage"],
  "host_permissions": [
    "https://www.sellersprite.com/*",
    "http://127.0.0.1:8001/*"
  ]
}
```

明确不申请 Cookie、History、Downloads、Clipboard 和全局 Tabs 权限。

### 13.2 Token 生命周期

1. 后端首次启动生成 `secrets.token_urlsafe(32)`。
2. Token 写入 `.browser-bridge-token`，权限设置为 `0600`。
3. 文件由根 `.gitignore` 忽略。
4. 扩展从回环配置接口读取 Token，并写入 `chrome.storage.local`。
5. Token 通过 WebSocket 首帧发送，不进入请求 URL。
6. 收到 1008 认证失败时，扩展删除缓存 Token 并重新读取配置。
7. 轮换方式是删除本机 Token 文件并重启后端；扩展会自动重新获取。

### 13.3 威胁模型

| 威胁 | 当前缓解 | 剩余风险 |
| --- | --- | --- |
| 任意网页连接本地 WS | 校验 `chrome-extension://` Origin + Token | 恶意扩展可能伪造同类 Origin |
| Token 出现在访问日志 | 使用认证首帧，不用查询参数 | 本机调试工具仍可观察扩展消息 |
| Token 被提交 Git | `.gitignore` + 0600 | 拥有本机用户权限的进程可读取 |
| 页面注入扩大权限 | 固定 SellerSprite host permission | 站点自身被攻陷时 DOM 数据不可信 |
| 模型篡改用户参数 | Runner 强制回写用户 ASIN/筛选/上限 | 模型分析仍可能产生错误推断 |
| 多扩展同时控制页面 | 单连接接管 + 独立标签页 | 接管会让旧任务失败 |
| CDP 暴露导致浏览器接管 | 文档要求回环/隧道/内网认证 | 配置错误仍可能暴露高权限端口 |
| 报告泄露 | 默认本机目录且 Git 忽略 | 同机用户、备份软件可能访问 |

安全边界结论：当前方案用于单用户本机开发，能防止普通网页直接调用桥接，但不防御已经控制本机账号或安装恶意扩展的攻击者。

## 14. 错误处理

| 故障 | 行为 |
| --- | --- |
| 扩展未连接 | 状态返回 connected=false；open/scrape 返回 503 或任务失败 |
| Origin/Token 无效 | WebSocket 1008 关闭 |
| 新扩展接管 | 旧 socket 1012 关闭；旧 pending Future 抛错 |
| 登录失效 | 返回明确登录错误，不继续分析 |
| 页面结构变化 | 选择器或指标列校验失败，任务 failed |
| Codex 子进程退出 | 所有 pending 请求收到 `CodexProcessExited` |
| App Server 协议错误 | `CodexProtocolError` 保留服务端 message |
| 动态工具未调用 | Run failed：Codex 没有调用工具 |
| 任务总超时 | 300 秒后 Run failed |
| 报告写入失败 | 工具调用失败，不向 Codex 返回伪成功 |

前端把 API `detail` 或 Run `error` 显示为错误横幅。当前没有错误码枚举，客户端主要依赖中文可读消息。

## 15. 配置

| 环境变量 | 默认值 | 设计说明 |
| --- | --- | --- |
| `CODEX_BIN` | `codex` | App Server 可执行文件 |
| `SELLERSPRITE_BROWSER_MODE` | `extension` | extension / persistent / cdp |
| `SELLERSPRITE_BRIDGE_TOKEN_FILE` | `.browser-bridge-token` | 本机桥接密钥路径 |
| `SELLERSPRITE_BROWSER_CHANNEL` | `chrome` | Playwright channel |
| `SELLERSPRITE_HEADLESS` | `false` | 持久化模式是否无头 |
| `SELLERSPRITE_PROFILE_DIR` | `.browser-profile` | 独立浏览器状态目录 |
| `SELLERSPRITE_CDP_URL` | 空 | 非空时强制 cdp 模式 |
| `SELLERSPRITE_OUTPUT_DIR` | `outputs` | 产物目录 |
| `SELLERSPRITE_MAX_KEYWORDS` | `200` | 服务端抓取上限，最小为 1 |
| `SELLERSPRITE_CORS_ORIGINS` | localhost/127.0.0.1:5174 | Web UI 允许来源 |

配置错误采用启动失败策略：未知 browser mode 或 `cdp` 模式缺少 URL 时抛出 `ValueError`。

## 16. 前端设计

Web UI 是无路由单页：

- 初始化时读取浏览器状态和桥接配置。
- 每 2.5 秒刷新浏览器状态。
- 任务运行期间每 1.2 秒轮询 Run。
- `awaiting_review` 时暂停任务轮询；提交人工意见后用接口响应恢复界面，再继续轮询修订或后续轮次。
- 扩展模式未连接时显示一次性安装步骤和可复制目录。
- 扩展未连接时禁用“打开日常 Chrome”和“启动 Agent”。
- 第一阶段结束后展示人工确认卡片，可填写意见并“退回修改”或“同意并继续”。
- 展示每轮人工意见、修订流和确认后的执行方案；完成后提供基础产物及审核产物下载。

响应式断点：

- 大于 900px：300px 固定侧栏 + 主内容。
- 小于等于 900px：上下布局，架构卡片双列。
- 小于等于 620px：架构卡片和表单单列，禁止横向溢出。

## 17. 测试策略

### 17.1 自动测试

| 测试 | 覆盖内容 |
| --- | --- |
| `test_browser_parser.py` | 拆表映射、数值、百分比、无排名 |
| `test_browser_bridge.py` | Token、握手、RPC、连接接管、文件权限 |
| `test_extension_browser.py` | 扩展适配器状态、解析和 coverage |
| `test_agent_review.py` | 同线程恢复、同意续跑、退回修订和状态回环 |
| `test_config.py` | 默认模式和 CDP 配置校验 |
| `test_models.py` | ASIN、人工审核动作和意见校验 |
| `test_reports.py` | 基础报告、人工意见和确认后报告生成 |
| `dynamic_tool_smoke.py` | 真实 Codex App Server dynamicTools 往返 |
| TypeScript build | 前端类型与生产构建 |
| `node --check` | 扩展脚本语法 |
| Manifest JSON parse | 扩展清单格式 |

执行：

```bash
make test
make build
make smoke-protocol
```

### 17.2 手工验收

1. 在日常 Chrome 加载未打包扩展，角标显示 `ON`。
2. Web UI 从“等待扩展”切换到“已连接”。
3. 点击“打开日常 Chrome”只打开/激活扩展专用标签页。
4. 已登录账号无需再次登录；未登录时完成一次登录。
5. 用 `B07Z82895W` 分别运行三种筛选模式。
6. 校验页面首关键词、数量和报告 CSV 一致。
7. 第一轮分析完成后确认状态停在 `awaiting_review`，且 App Server 子进程已退出。
8. 填写意见并退回，确认修订后再次出现人工确认卡片，页面数据不被重复抓取。
9. 同意并继续，确认沿用原 `thread_id`、生成后续方案和两份审核产物。
10. 后端重启后扩展自动重连。
11. 删除 Token 文件并重启，确认扩展收到 1008 后自动刷新 Token。
12. 抓取进行中关闭扩展，确认任务明确失败而不是永久挂起。

## 18. 变更约束

修改以下内容时必须同步更新本文：

- REST 路径、字段或 Run 状态。
- WebSocket 消息、认证流程、超时或连接数量。
- Manifest 权限或允许域名。
- 动态工具 schema、Agent 指令或 App Server 事件映射。
- 卖家精灵 DOM 选择器和指标列映射。
- 输出文件名、CSV 字段或广告规则。
- 浏览器模式、端口和部署边界。

涉及 Codex App Server 协议升级时，应先核对 [OpenAI 官方 App Server 文档](https://learn.chatgpt.com/docs/app-server)，再运行 `make smoke-protocol`。
