# 卖家精灵关键词代理：系统架构

> 文档状态：已实现（As Built）  
> 更新日期：2026-08-24  
> 适用工程：`sellersprite-keyword-agent`

快速导航：[系统上下文](#3-系统上下文) · [核心调用链](#5-核心调用链) · [部署拓扑](#6-部署拓扑) · [信任边界](#7-信任边界与数据边界) · [架构决策](#8-关键架构决策) · [当前限制](#10-当前限制) · [演进路线](#11-演进路线)

## 1. 架构目标

本工程把“用户输入 Amazon ASIN，浏览器读取卖家精灵关键词，Codex 生成分析，人工确认后继续执行”拆成可独立演进的五个能力：

1. React 提供任务输入、状态查看、人工确认和报告下载界面。
2. FastAPI 负责任务生命周期、人工审核关卡、浏览器桥接和文件服务。
3. Codex App Server 负责规划、动态工具调用和中文分析。
4. Chrome 扩展或 Playwright 浏览器适配器负责确定性的页面操作和数据提取。
5. 持久 Codex thread 在人工确认后通过 `thread/resume` 继续同一上下文的后续流程。

核心目标：

- 默认复用用户日常 Chrome 已有的卖家精灵登录态。
- 不读取、复制或导出 Cookie、密码和身份令牌。
- 让模型只负责推理，页面操作、参数约束和数据解析由确定性代码负责。
- 保留本机独立 Chrome、远程 Linux Chromium 和 CDP 三种部署路径。
- 页面结构或登录状态异常时显式失败，不允许模型猜测缺失数据。

非目标：

- 不绕过卖家精灵登录、验证码、套餐权限或访问控制。
- 不把本地浏览器桥接端口直接暴露到公网。
- 当前版本不提供多租户、跨主机设备配对、任务持久化和分布式队列。
- 不复用或控制 Codex 桌面应用内部的 Browser 插件实例。

## 2. 协议边界

Codex App Server 是 Codex 富客户端集成接口，支持认证、会话、审批和流式 Agent 事件；协议使用双向 JSON-RPC 2.0 语义，默认 `stdio` 传输为逐行 JSON。官方文档说明见 [Codex App Server](https://learn.chatgpt.com/docs/app-server)。

本工程使用实验性 `dynamicTools`：Codex 发出 `item/tool/call` 后，由 FastAPI 客户端执行 `seller_sprite_reverse_keywords`，再把结构化结果写回 App Server。

App Server 文档没有提供导出 Codex 桌面 Browser/Chrome 插件实例的接口，因此“不能直接复用桌面插件”是基于公开协议边界的工程判断。本工程通过自有 Manifest V3 扩展解决日常 Chrome 登录态复用问题。

## 3. 系统上下文

```mermaid
flowchart LR
    User[用户] -->|ASIN / 筛选条件| Web[React Web UI]
    Web -->|REST + 轮询| API[FastAPI]
    API -->|JSON-RPC over stdio| Codex[Codex App Server]
    Codex -->|item/tool/call| API
    API -->|待确认分析| Web
    User -->|同意 / 退回 + 人工意见| Web
    API -->|thread/resume + turn/start| Codex

    API --> Adapter{BrowserAdapter}
    Adapter -->|默认| Bridge[本机 WebSocket 桥接]
    Bridge --> Extension[Manifest V3 扩展]
    Extension -->|DOM 操作| SellerSprite[卖家精灵]

    Adapter -->|回退| Playwright[Playwright / CDP]
    Playwright --> SellerSprite

    API --> Reports[(本地报告目录)]
    Web -->|下载| Reports
```

系统外部依赖只有三类：

- Codex CLI/App Server：Agent 推理与动态工具协议。
- Chrome/Chromium：已登录页面的实际执行环境。
- 卖家精灵：关键词反查数据来源。

## 4. 运行时组件

| 组件 | 技术 | 主要职责 | 持久状态 |
| --- | --- | --- | --- |
| Web UI | React、TypeScript、Vite | 创建任务、轮询状态、展示关键词和分析、提交人工确认、下载报告 | 无 |
| API 服务 | FastAPI、Uvicorn | REST API、WebSocket 握手、CORS、静态报告服务 | 无 |
| Run Manager | Python asyncio | 创建 `RunRecord`、启动后台任务、聚合 Codex 事件 | 仅内存 |
| Codex 客户端 | Python subprocess | 启动 `codex app-server`、实现 JSONL 请求/响应和事件分发 | 每任务一个临时进程 |
| Agent Runner | Python | 注册动态工具、约束工具参数、协调抓取、人工审核和同线程续跑 | Run 在内存；Codex thread 持久化 |
| BrowserAdapter | Python Protocol | 统一 `status/open_login/scrape/close` 接口 | 依实现而定 |
| ChromeExtensionBridge | FastAPI WebSocket | Token 认证、单连接接管、请求关联、超时和断线清理 | Token 文件 |
| Chrome 扩展 | Manifest V3、JavaScript | 在专用标签页提交 ASIN、筛选、翻页、提取 DOM | Chrome storage |
| Playwright 适配器 | Playwright Python | 独立持久化 Chrome 或 CDP 回退 | 浏览器 Profile |
| Report Writer | Python csv/json | 生成关键词产物、人工意见历史和确认后执行报告 | 本地文件 |

## 5. 核心调用链

```mermaid
sequenceDiagram
    actor U as 用户
    participant W as React
    participant F as FastAPI / Runner
    participant C as Codex App Server
    participant B as BrowserAdapter
    participant E as Chrome 扩展
    participant S as 卖家精灵

    U->>W: 输入 ASIN 并启动 Agent
    W->>F: POST /api/runs
    F-->>W: 202 + runId
    F->>C: initialize / thread/start / turn/start
    C-->>F: item/tool/call
    F->>F: 固定 ASIN、筛选类型和最大条数
    F->>B: scrape(...)
    B->>E: WS request(action=scrape)
    E->>S: 打开专用标签页并提交查询
    S-->>E: 关键词表与商品摘要
    E->>E: 筛选、翻页、合并页面行
    E-->>B: rawRows + product + coverage
    B->>B: 解析、去重、类型转换
    B-->>F: 结构化关键词 JSON
    F->>F: 写入 MD / CSV / JSON
    F-->>C: dynamic tool result
    C-->>F: item/agentMessage/delta
    F-->>W: awaiting_review + 第一阶段分析
    U->>W: 人工意见 + 同意/退回
    W->>F: POST /api/runs/{runId}/review
    alt 退回修改
        F->>C: thread/resume + turn/start(修订意见)
        C-->>F: 修订分析
        F-->>W: awaiting_review
    else 同意继续
        F->>C: thread/resume + turn/start(确认意见)
        C-->>F: 后续执行方案
        F->>F: 写入人工意见 JSON 与确认后报告
    end
    loop 任务未结束
        W->>F: GET /api/runs/{runId}
        F-->>W: 状态、分析增量、结果
    end
    F-->>W: completed + 审核后 artifacts
```

关键约束：

- Codex 可以决定何时调用工具，但不能扩大用户输入的 ASIN、筛选类型或最大数量。
- 浏览器返回原始页面行，Python 统一解析为稳定的数据结构。
- 报告在工具结果回传 Codex 之前写入，确保即使分析阶段异常，已抓取数据仍可检查。
- 每次任务使用持久 Codex thread；第一轮 App Server 进程退出后保留 `thread_id`，人工确认时由新进程 `thread/resume` 并追加新的 `turn/start`。
- 修订轮次不重新抓取页面；后续轮次使用同一线程里的真实工具结果和人工意见，避免上下文漂移。

## 6. 部署拓扑

### 6.1 Mac 本地默认模式

```mermaid
flowchart TB
    subgraph Mac[同一台 Mac]
        UI[React :5174]
        API[FastAPI :8001]
        CLI[codex app-server 子进程]
        Chrome[日常 Chrome]
        Ext[卖家精灵桥接扩展]
        UI --> API
        API --> CLI
        API <-->|ws://127.0.0.1:8001| Ext
        Ext --> Chrome
    end
    Chrome -->|HTTPS| SS[SellerSprite]
```

特点：

- `SELLERSPRITE_BROWSER_MODE=extension`。
- 扩展与后端必须位于同一台机器。
- 扩展只连接固定回环地址，不支持远程 WebSocket。
- 新建的自动化标签页共享日常 Chrome Profile，因此复用现有登录态。

### 6.2 Linux 持久化模式

```mermaid
flowchart LR
    UI[Web UI] --> API[Linux FastAPI]
    API --> CLI[Linux Codex App Server]
    API --> PW[Playwright]
    PW --> Chromium[持久化 Chromium Profile]
    Chromium --> SS[SellerSprite]
```

特点：

- 设置 `SELLERSPRITE_BROWSER_MODE=persistent`。
- 首次登录需可见桌面、VNC 或虚拟显示器。
- 登录状态保存在 `.browser-profile/`，不得提交 Git。

### 6.3 受控 CDP 模式

- 配置 `SELLERSPRITE_CDP_URL` 后自动切换为 `cdp`。
- CDP 只应通过回环地址、SSH 隧道或已认证的内网访问。
- 禁止将未认证的 Chrome DevTools 端口暴露到公网。

Mac 日常 Chrome 与远程 Linux Agent 的跨机桥接当前明确不支持；如需支持，必须新增 TLS、设备配对、双向认证、密钥轮换和撤销机制。

## 7. 信任边界与数据边界

```mermaid
flowchart LR
    subgraph LocalApp[本地应用信任区]
        UI[React]
        API[FastAPI]
        Token[(0600 Token)]
        Reports[(outputs)]
    end
    subgraph Browser[浏览器信任区]
        Ext[Chrome 扩展]
        Tab[卖家精灵专用标签页]
    end
    subgraph External[外部服务]
        Codex[Codex 服务]
        SS[SellerSprite]
    end

    UI --> API
    Token --> API
    API <-->|Token + Extension Origin| Ext
    Ext --> Tab
    Tab --> SS
    API --> Codex
    API --> Reports
```

数据处理原则：

- 扩展不声明 Cookie 权限，不调用 Cookie API。
- 扩展只声明 `https://www.sellersprite.com/*` 和本机后端访问权。
- Token 只存在本机文件、扩展本地存储和 WebSocket 首帧，不进入 URL。
- 报告包含页面可见的商品和关键词数据，默认保存在本地 `outputs/`。
- 结构化关键词会作为动态工具结果发送给 Codex 用于分析；报告中必须明确页面事实与模型推断的区别。
- CORS 仅允许本工程 5174 前端；API 本身没有用户账号体系，安全前提是只绑定回环地址。

## 8. 关键架构决策

| 决策 | 选择 | 原因 | 代价 |
| --- | --- | --- | --- |
| Agent 集成 | Codex App Server `dynamicTools` | 保留 Codex 会话/事件语义，同时由客户端提供确定性工具 | 实验性 API 可能变化 |
| 人工审核 | `awaiting_review` + REST 决策 | 把业务确认和 Codex 内建命令审批分离，人工意见可审计 | 等待状态依赖进程内 Run |
| 会话续跑 | 持久 thread + `thread/resume` | 新 App Server 进程仍能沿用工具结果、分析和人工上下文 | 会在本机 Codex 会话存储中保留 rollout |
| 默认浏览器 | 日常 Chrome 扩展 | 直接复用现有登录态，不复制 Cookie | 需要用户手动加载扩展 |
| 浏览器抽象 | `BrowserAdapter` | extension、persistent、cdp 可互换 | 需要维护多实现一致性 |
| 桥接传输 | 回环 WebSocket | 支持扩展主动连接和双向请求 | 仅适合同机部署 |
| 桥接认证 | 0600 随机 Token + Origin | 避免任意网页调用本地浏览器能力 | 不防御已控制本机账号的恶意进程 |
| 自动化标签页 | 扩展专用标签页 | 不抢占用户正在浏览的页面 | 额外占用一个标签页 |
| 任务存储 | 进程内 `RunStore` | Demo 简单、无外部依赖 | 重启丢失状态，不支持多实例 |
| 报告存储 | 本地文件 | 可审计、可下载、易于开发 | 无对象存储生命周期和权限控制 |
| 前端更新 | REST 轮询 | 实现简单、故障边界清晰 | 高频状态请求，非实时推送 |

## 9. 质量属性

### 安全性

- 最小扩展权限；无 Cookie、History、Downloads 和全局 Tabs 权限。
- WebSocket 首帧认证，Token 不进入 URL/访问日志。
- 无效 Origin、无效 Token 和超过 5 秒未认证连接均被拒绝。
- Codex thread 使用只读 sandbox 和 `approvalPolicy=never`，动态工具只暴露一个固定函数；当前 CLI 会在 `thread/resume` 时恢复线程工具，因此 Runner 对人工审核阶段的任何工具调用统一返回拒绝，防止重复抓取。

### 可靠性

- 桥接请求使用 UUID 关联，断线时立即失败所有 pending future。
- 新扩展连接会接管旧连接，避免同一页面被多个扩展并发控制。
- 浏览器适配器内部锁保证单个浏览器实例串行抓取。
- 页面结构、登录、套餐或超时异常会进入 `failed`，不返回伪造数据。

### 可维护性

- 页面原始行提取与 Python 字段解析分离。
- 适配器协议隔离浏览器实现，Agent Runner 不感知 Chrome/Playwright 差异。
- 报告生成器独立，可替换为数据库、对象存储或消息队列消费者。
- 关键协议和解析逻辑均有单元测试。

### 可移植性

- Mac 使用 Chrome 扩展。
- Linux 使用 persistent Chromium。
- 已有浏览器基础设施可使用 CDP。
- 前端和 API 端口与仓库内 `workflow-console` 分离。

## 10. 当前限制

1. `RunStore` 仅在内存中，后端重启后任务状态和待处理人工确认会消失；Codex thread 本身仍在本机会话存储中，但当前没有自动重建 Run 索引。
2. 一个后端只维护一个扩展连接，新连接会接管旧连接。
3. REST API 没有登录鉴权，只适用于回环地址上的单用户开发环境。
4. 扩展桥接只允许固定 `127.0.0.1:8001`，不支持跨主机。
5. DOM 选择器依赖卖家精灵当前页面结构，站点改版需要同步更新。
6. 没有全局任务队列、速率限制、重试策略或任务取消接口。
7. 前端使用轮询而非 SSE/WebSocket 推送。
8. 报告文件没有清理策略、加密和访问审计。
9. Chrome 扩展需要用户在 `chrome://extensions` 手动确认安装。
10. App Server 动态工具能力具有实验性，升级 Codex CLI 时需要运行协议冒烟测试。

## 11. 演进路线

### P0：稳定单机使用

- 增加真实登录页面的选择器回归样例和版本探测。
- 增加运行中任务取消和浏览器超时后的恢复按钮。
- 增加后端结构化日志与运行 ID 关联。

### P1：可恢复服务

- 用 SQLite/PostgreSQL 持久化 Run、事件和产物索引。
- 把“已同意”的人工意见沉淀为带 ASIN、站点和数据版本的经验库；后续任务检索引用时保留来源，不自动学习被退回结论。
- 引入单机任务队列、幂等键、重试退避和结果缓存。
- 使用 SSE 推送任务状态，降低轮询流量。
- 增加报告保留期和清理任务。

### P2：远程与多用户

- 增加用户认证、项目隔离、审计日志和对象存储。
- 设计设备配对、双向 TLS、短期凭证和撤销列表。
- 每用户/每工作区独立浏览器会话与任务配额。
- 评估容器化浏览器池，取代单一浏览器锁。

## 12. 代码入口

- API 与装配：[`backend/app/main.py`](../backend/app/main.py)
- Agent 编排：[`backend/app/agent.py`](../backend/app/agent.py)
- Codex JSONL 客户端：[`backend/app/codex_client.py`](../backend/app/codex_client.py)
- 浏览器协议与 Playwright：[`backend/app/browser.py`](../backend/app/browser.py)
- 扩展桥接：[`backend/app/browser_bridge.py`](../backend/app/browser_bridge.py)
- 扩展适配器：[`backend/app/extension_browser.py`](../backend/app/extension_browser.py)
- Chrome Service Worker：[`chrome-extension/service-worker.js`](../chrome-extension/service-worker.js)
- Web UI：[`frontend/src/App.tsx`](../frontend/src/App.tsx)
- 详细设计：[`DESIGN.md`](./DESIGN.md)
