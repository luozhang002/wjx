# 卖家精灵关键词代理

一个独立的 Codex App Server 工程：用户输入 Amazon ASIN，Codex 通过实验性 `dynamicTools` 调用后端浏览器工具，工具在已登录的卖家精灵页面完成关键词反查、分页提取和结构化报告生成。Codex 基于真实数据输出第一阶段中文分析后暂停，等待人工同意或退回；确认后恢复同一 Codex 会话继续执行下一阶段。

## 文档导航

- [系统架构](./docs/ARCHITECTURE.md)：系统边界、组件、调用链、部署拓扑、信任边界和架构决策。
- [详细设计](./docs/DESIGN.md)：REST/WS 协议、状态机、动态工具、浏览器算法、数据模型、安全和测试。
- [亚马逊广告智能运营系统设计报告](./docs/AMAZON_AD_OPS_PRODUCT_DESIGN.md)：从当前 Demo 演进为可持续分析、审批、执行与观察的广告软件产品方案。
- [Chrome 扩展说明](./chrome-extension/README.md)：扩展安装方法和最小权限边界。

## 为什么这样设计

Codex App Server 能管理认证、会话、轮次、审批和流式事件，也支持客户端提供实验性动态工具。动态工具被调用时，App Server 会向 FastAPI 客户端发出 `item/tool/call` 请求，FastAPI 执行浏览器操作后通过 JSON-RPC 返回工具结果。详见 [Codex App Server 官方文档](https://learn.chatgpt.com/docs/app-server#dynamic-tool-calls-experimental)。

但 App Server 本身不会自动获得 Codex 桌面应用里的 Browser/Chrome 插件实例，也不会继承桌面浏览器的登录态。这是根据 App Server 协议边界作出的工程判断：`dynamicTools` 把工具调用交回客户端执行，并没有导出桌面 Browser 插件的接口。因此本工程增加自己的 Manifest V3 Chrome 扩展和本地桥接：

```text
React 任务界面
      │ REST + 轮询
FastAPI / Run Manager
      │ JSON-RPC over stdio
Codex App Server ── item/tool/call ──▶ BrowserAdapter
      ▲                                  │
      │                           本机令牌认证 WebSocket
      │                                  ▼
      └────── 结构化关键词 JSON ── Chrome 扩展 ── 日常 Chrome 专用标签页
                         │
                  MD / CSV / JSON 报告
      │
      ├── awaiting_review ◀── 人工意见：同意 / 退回
      │
      └── thread/resume + 新 turn ──▶ 修订分析或确认后执行方案
```

- 本地默认：Manifest V3 扩展运行在日常 Chrome 中，直接使用该浏览器已有的卖家精灵登录态。
- 本地回退：Playwright 可启动独立、可见的 Chrome，并把登录态保存在 `.browser-profile/`。
- 远程 Linux：可在 Linux 上运行持久化 Chromium，或将 `SELLERSPRITE_CDP_URL` 指向受控浏览器的 CDP 地址。
- Codex 负责决定何时调用工具和如何分析数据；登录、页面操作、提取和报告落盘由后端确定性代码完成。

扩展使用 Chrome 官方的 [`chrome.scripting`](https://developer.chrome.com/docs/extensions/reference/api/scripting) API 注入受控页面函数，并按 Chrome 116+ 的 [Manifest V3 WebSocket 保活方式](https://developer.chrome.com/docs/extensions/how-to/web-platform/websockets)连接本地服务。

## 已实现

- 直接复用日常 Chrome 的卖家精灵登录态，不复制 Cookie、密码或身份令牌。
- 扩展只获得 `sellersprite.com` 和本机 `127.0.0.1:8001` 权限。
- 扩展使用自己的自动化标签页，不抢占或改写用户正在浏览的标签页。
- FastAPI 与扩展之间使用本机 WebSocket、随机 Token 和扩展 Origin 校验。
- 保留独立持久化 Chrome 和远程 CDP 两种回退适配器。
- 输入并校验 10 位 ASIN，当前支持 Amazon 美国站。
- 支持全部流量词、主要流量词、精准长尾词三种模式。
- 支持跨页提取，单次上限默认 200 条。
- 按页面实际结构合并三个同步表：指标表、关键词表、操作表。
- 提取流量占比、自然/广告排名、月搜索量、月购买量、购买率、竞品数和 PPC 区间。
- Codex App Server 实验性动态工具调用与中文机会分析。
- 第一阶段完成后进入人工确认关卡，支持填写意见、退回修订和同意续跑。
- 人工确认通过持久 `thread_id` 和 `thread/resume` 追加到同一 Codex 上下文，不重新抓取页面。
- 每次任务先生成 `report.md`、`keywords.csv`、`ad-plan.csv`、`raw-data.json`；人工操作后增加 `human-reviews.json`，确认完成后增加 `reviewed-report.md`。
- 前端展示实时阶段、商品摘要、关键词表、Codex 分析、人工意见历史、确认后执行方案和报告下载。

开发验证时，ASIN `B07Z82895W` 在登录账号可见的未筛选结果中报告了 1,618 个流量词，默认界面每页 50 条。这个数量会随卖家精灵数据和账号权限变化，代码不会把它写死。

## 人工确认流程

1. Agent 抓取关键词并完成第一阶段分析，任务停在“等待人工确认”，此时不占用 App Server 子进程。
2. 选择“退回修改”时必须填写意见；系统恢复同一 Codex thread 生成完整替代分析，然后再次等待确认。
3. 选择“同意并继续”时意见可选；系统恢复同一 thread，把人工意见作为新 turn 输入，生成关键词分组、广告结构、竞价、风险和 7 天验证方案。
4. 每轮人工动作写入 `human-reviews.json`，最终分析、意见和后续方案合并到 `reviewed-report.md`。

这套业务人工确认与 Codex 对命令/文件变更的内建安全审批不同：前者决定业务流程能否进入下一阶段，后者控制工具执行权限。
当前版本先实现“单任务内经验注入与审计”，不会把某次意见自动影响其他 ASIN；跨任务经验库列在架构演进路线中，避免未经筛选的意见污染后续任务。

## 启动

要求：Python 3.12+、Node.js 20+、已登录 Codex CLI、Chrome 116+。

```bash
cd sellersprite-keyword-agent
make setup
make dev
```

打开 [http://127.0.0.1:5174](http://127.0.0.1:5174)。后端监听 `http://127.0.0.1:8001`，不会与 `workflow-console` 的 5173/8000 冲突。

第一次使用需要把仓库内扩展加载到日常 Chrome：

1. 保持 `make dev` 运行，在日常 Chrome 地址栏打开 `chrome://extensions`。
2. 开启“开发者模式”，点击“加载已解压的扩展程序”。
3. 选择本工程的 `sellersprite-keyword-agent/chrome-extension` 目录。网页上会显示可复制的绝对路径。
4. 扩展自动从 `127.0.0.1:8001` 读取本机配置；扩展图标角标显示 `ON`，网页状态变为“扩展已连接”。
5. 点击“打开日常 Chrome”。如果该 Chrome 原本已经登录卖家精灵，无需再次登录；否则在打开的专用标签页登录一次。

扩展安装是 Chrome 的高权限操作，需要用户在扩展管理页亲自确认，项目不会静默安装扩展。
仓库中的 `chrome-extension` 代码更新后，也需要在 `chrome://extensions` 中对该扩展点击一次“重新加载”；只刷新 5174 页面不会更新已经运行的 Service Worker。

## 配置

复制 `.env.example` 为 `.env` 后按需修改：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `CODEX_BIN` | `codex` | Codex CLI 路径 |
| `SELLERSPRITE_BROWSER_MODE` | `extension` | `extension`、`persistent` 或 `cdp` |
| `SELLERSPRITE_BRIDGE_TOKEN_FILE` | `.browser-bridge-token` | 扩展桥接随机 Token 文件，权限为 `0600` 且不会提交 Git |
| `SELLERSPRITE_BROWSER_CHANNEL` | `chrome` | Playwright 浏览器通道 |
| `SELLERSPRITE_HEADLESS` | `false` | 是否无头运行；首次登录应为 `false` |
| `SELLERSPRITE_PROFILE_DIR` | `.browser-profile` | 独立登录态目录 |
| `SELLERSPRITE_CDP_URL` | 空 | 远程 Chromium CDP 地址；设置后优先使用 |
| `SELLERSPRITE_OUTPUT_DIR` | `outputs` | 报告输出目录 |
| `SELLERSPRITE_MAX_KEYWORDS` | `200` | 服务端单次最大提取数 |

## 远程 Linux 部署

前后端可以完整部署到 Linux，Mac 上的 App Server 不参与运行。Linux 需要完成两类认证：

1. `codex login`：用于 Linux 上的 Codex App Server，可与 Mac 使用同一 OpenAI 账号，但会话文件和本地配置不会自动跨机器同步。
2. 卖家精灵登录：保存在 Linux 的持久化浏览器目录，或由独立远程浏览器服务提供 CDP。

当前扩展桥接刻意只接受本机回环连接，因此 Mac 日常 Chrome 不会直接控制远程 Linux 后端。Linux 部署应设置 `SELLERSPRITE_BROWSER_MODE=persistent`，或配置 `SELLERSPRITE_CDP_URL`。如果未来确实需要 Mac Chrome 与 Linux Agent 跨机连接，应单独设计 TLS、设备配对、双向认证和权限撤销，不能把当前 WebSocket 端口直接暴露到公网。

建议用虚拟显示器或远程桌面完成首次卖家精灵登录，之后再根据站点兼容性决定是否启用无头模式。CDP 不应直接暴露在公网，应通过本机回环、SSH 隧道或受认证的内部网络访问。

## 数据与合规边界

- 仅抓取当前登录账号和套餐在页面上可见的数据，不绕过登录、验证码、订阅限制或访问控制。
- 不读取、导出或记录浏览器 Cookie、密码和身份令牌。
- WebSocket 只接受随机 Token 和 `chrome-extension://` Origin；Token 文件由 Git 忽略。
- 扩展只控制它自己创建并记录的卖家精灵标签页；重新加载扩展会建立新的专用标签页。
- 页面字段和 CSS 结构可能变化；等待超时或表格结构异常时任务会明确失败，不会用搜索结果或模型猜测代替。
- `captured < reported_total` 表示按任务上限截取，报告会保留覆盖范围和来源 URL。
- 批量任务应串行或限速执行，并遵守卖家精灵服务条款。

## 测试

```bash
make test
make build
make smoke-protocol
```

后端单元测试使用真实页面结构样例验证拆表合并与数字解析，不需要登录卖家精灵；`smoke-protocol` 使用临时会话验证真实 Codex App Server 会发出并接受动态工具调用；真实浏览器任务需要有效账号登录态。
