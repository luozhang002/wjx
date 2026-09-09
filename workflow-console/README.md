# Codex App Server + FastAPI + React 中文演示

一个可运行的 Codex App Server 全栈接入示例：

```text
React（浏览器）
    │ WebSocket /ws
    ▼
FastAPI 桥接服务
    │ stdin/stdout · JSONL
    ▼
codex app-server
    │
    └── Codex 模型、工具、沙箱和当前工作区
```

它演示了以下核心链路：

- App Server 的 `initialize` / `initialized` 握手
- `model/list` 动态模型列表
- `thread/start`、`thread/resume`
- `thread/list` 历史会话列表与 `thread/read` 完整消息恢复
- 新会话即时出现在侧边栏，首条消息即时成为会话预览
- 会话归档与安全永久删除（停止轮次、取消订阅、持久化待删除队列）
- `turn/start` 和 `turn/interrupt`
- `item/agentMessage/delta` 流式文本
- 轮次、工具、命令、文件变更等事件流
- 命令执行、文件修改、附加权限的前端人工审批
- 工作目录允许名单、沙箱与审批策略
- 推荐提示词单击后直接创建轮次
- 文件选择、拖放与剪贴板粘贴上传、附件列表和上传进度
- 图片发送前缩略图、消息内预览与大图查看，音频播放器和通用文件卡片
- 图片发送前按 `model/list.inputModalities` 校验模型视觉能力
- 图片/音频原生输入，以及代码、文本、CSV、PDF、Office 等工作区文件理解

## 为什么使用后端桥接

浏览器无法安全地直接启动本地进程，也不应该直接持有 Codex 的本地会话。FastAPI 为每个浏览器 WebSocket 连接启动一个独立的 `codex app-server` 子进程，通过默认的 stdio JSONL 协议通信，再把结构化事件转发给 React。

官方文档也标注 App Server 自身的 TCP WebSocket 传输仍处于实验性、不受支持状态。本演示因此把它限制在后端进程内，采用默认的标准输入输出传输。

## 环境要求

- Python 3.11+
- Node.js 20+
- 已安装并完成登录的 Codex CLI

检查 Codex：

```bash
codex --version
codex login status
```

如果你使用 Codex/ChatGPT 桌面应用内置的二进制，也可以显式设置：

```bash
export CODEX_BIN=/Applications/ChatGPT.app/Contents/Resources/codex
```

## 快速启动

安装依赖：

```bash
make setup
```

一条命令同时启动前后端：

```bash
make dev
```

或者分别在两个终端启动：

```bash
make backend
make frontend
```

打开 [http://127.0.0.1:5173](http://127.0.0.1:5173)。

## Linux 远程运行

本项目可以整体部署到远程 Linux。推荐让浏览器只负责操作界面，由 Linux 运行 FastAPI、Codex App Server 和实际仓库：

```text
Mac 浏览器
    │ HTTPS / WebSocket
    ▼
Linux 反向代理
    ├── React 静态文件
    └── FastAPI / Codex App Server
            └── Linux 仓库与本地 Codex 会话
```

Linux 安装 Codex CLI 后，可以使用与 Mac 相同的 ChatGPT 账号登录；这会沿用该账号对应的订阅访问权限和工作区策略。账号登录不等于本地数据同步：Mac 与 Linux 的仓库、配置、技能、MCP 和本地会话记录仍分别保存在各自主机上。官方也将 `codex resume` 描述为搜索本地会话。

当前 `make dev` 只监听 `127.0.0.1`，适合本机开发。远程部署应构建前端静态文件，并通过 Nginx、Caddy 等反向代理以 HTTPS/WSS 暴露前端、`/api` 和 `/ws`；不要直接把 Vite 开发服务器或未认证的 FastAPI 服务暴露到公网。多人使用时，不要让所有用户共享个人 ChatGPT 登录，应增加服务端身份认证、用户隔离和适合生产环境的凭证方案。

官方资料：[Codex 认证](https://learn.chatgpt.com/docs/auth)、[Codex CLI](https://learn.chatgpt.com/docs/codex/cli)。

## 配置

默认情况下，后端允许前端选择当前仓库及其子目录作为 Codex 工作目录。接入其他仓库时，设置绝对路径：

```bash
export CODEX_DEFAULT_CWD=/Users/me/code/my-project
export CODEX_ALLOWED_ROOTS=/Users/me/code/my-project,/Users/me/code/another-project
export CODEX_CORS_ORIGINS=http://localhost:5173
```

也可以复制 `.env.example` 作为配置参考。这个演示不会自动加载 `.env`；可以在 shell 中 `source`，或者按你的部署方式注入环境变量。

## 前后端消息约定

浏览器发送给 FastAPI：

```json
{ "type": "start_thread", "cwd": "/abs/repo", "sandbox": "workspace-write", "approvalPolicy": "on-request" }
{ "type": "prompt", "text": "概览这个仓库", "effort": "medium", "attachments": [] }
{ "type": "archive_thread", "threadId": "thr_123", "cwd": "/abs/repo" }
{ "type": "delete_thread", "threadId": "thr_123", "cwd": "/abs/repo" }
{ "type": "interrupt" }
{ "type": "approval_response", "requestId": 42, "decision": "accept" }
```

FastAPI 推给浏览器：

```json
{ "type": "ready", "models": [] }
{ "type": "thread_started", "threadId": "..." }
{ "type": "codex_event", "event": { "method": "item/agentMessage/delta", "params": {} } }
```

`codex_event.event` 保留 App Server 原始事件结构，所以很容易继续接入队列、审批中心、审计日志、Slack 或其他 AI 编排系统。

停止按钮会发送 `turn/interrupt`。前端同时监听中断请求的成功响应和最终的 `turn/completed(status: "interrupted")` 通知，不依赖两者的到达顺序；后端也会把轮次结束后的重复停止视为幂等成功，避免界面卡在“正在停止”。

## 会话列表与删除

`thread/start` 成功后，React 会立即把返回的会话插入左侧列表。发送第一条消息时会立即更新该条目的预览、时间和运行状态，因此不需要等待 `turn/completed` 或下一次 `thread/list`。轮次完成后再调用 `thread/list`，用 App Server 的持久化数据校正前端乐观状态。

单击历史会话只会恢复内容并更新选中态，不会改变左侧列表顺序。只有真正新建会话或发送新消息时，会话才会按最近活跃时间置顶；这样不会出现条目被点击后换位、下一次点击误选到其他会话的情况。

每条历史会话右侧都有管理按钮：

- **移入归档**调用 `thread/archive`，会话从普通 `thread/list` 中隐藏，但可以通过 `thread/unarchive` 恢复。
- **安全永久删除**会先持久化删除意图。本页面持有目标会话时，后端依次停止活动轮次、调用 `thread/unsubscribe`，再完成 `thread/delete`；目标会话的写入锁由其他 Codex 进程持有时，前端立即显示“待删除”，后台在写入锁释放后自动恢复并删除。
- 待删除队列默认保存在 `.codex-app-server/pending-deletions.json`，已被 `.gitignore` 忽略，因此刷新页面或重启后端不会丢失。可通过 `CODEX_DELETE_QUEUE_PATH` 改写位置。

两种操作都需要二次确认。外部会话执行前会先 `thread/read`，验证实际 `cwd` 与当前允许名单中的工作目录完全一致；当前页面持有的会话使用创建/恢复时已经校验过的工作目录，因此也支持在轮次运行期间安全删除。

## 文件上传与理解

前端输入框左下角的回形针可以选择文件，也可以把文件直接拖进输入框。光标位于输入框时，还可以用 `⌘V` / `Ctrl+V` 粘贴截图、复制的图片或剪贴板文件；普通文本粘贴不受影响。当前限制是每次最多 8 个附件、单文件最多 25 MB。

上传流程不是把大段 base64 塞进 WebSocket，而是：

```text
Browser multipart/form-data
    │ POST /api/files + cwd
    ▼
FastAPI 路径/大小/文件名校验
    │ 保存到 <cwd>/.codex-uploads/<uuid>/
    ▼
turn/start
    ├── 图片：localImage
    ├── 音频：localAudio（以本机 CLI schema 为准）
    └── 其他文件：受控工作区路径 + 文本指令，Codex 使用文件/终端工具读取
```

上传接口返回示例：

```json
{
  "id": "c98...",
  "name": "report.pdf",
  "path": "/absolute/workspace/.codex-uploads/c98.../report.pdf",
  "relativePath": ".codex-uploads/c98.../report.pdf",
  "size": 184321,
  "mimeType": "application/pdf",
  "kind": "document"
}
```

随后前端把这个对象放进 `prompt.attachments`。后端会再次解析真实路径，并强制要求文件位于当前会话工作目录的 `.codex-uploads` 下，因此浏览器不能借此让 Codex 读取允许名单之外的任意本机文件。

文本、Markdown、源码、JSON 和 CSV 通常可以直接用工作区工具读取。PDF、DOCX、XLSX 等二进制文档会由 Codex 根据当前环境中可用的命令或库进行解析；生产系统如果需要稳定、可审计的文档问答，建议在上传后增加专门的抽取/OCR 服务，将解析文本和页码元数据存入对象存储或向量库，再把检索结果交给 Codex。

上传文件默认保留在 `.codex-uploads`，这样历史会话恢复后相关路径仍然可用；该目录已加入 `.gitignore`。生产环境应按租户设置过期清理策略，而不是在发送轮次后立即删除。

发送后，图片会作为用户消息的一部分直接显示缩略图，点击可以查看大图；音频显示浏览器播放器；其他文件显示可在新标签页打开的文件卡片。恢复历史会话时，前端也会从 `localImage` / `localAudio` 消息内容中重建媒体预览。预览接口仍会复用上传路径校验，只能读取当前工作区 `.codex-uploads` 内的文件。

一个桥接 WebSocket 同一时刻只维护一个当前会话。轮次运行期间，前端会禁用历史会话切换和新建会话，后端也会拒绝 `thread/start` / `thread/resume`，防止旧轮次的流式事件显示到另一个会话中。图片发送前还会检查当前模型通过 `model/list` 声明的 `inputModalities`；不支持 `image` 时会在前端明确提示切换模型。

## 测试和构建

```bash
make test
make build
.venv/bin/python backend/scripts/e2e_smoke.py
.venv/bin/python backend/scripts/history_smoke.py
.venv/bin/python backend/scripts/upload_smoke.py
.venv/bin/python backend/scripts/thread_management_smoke.py
```

健康检查：

```bash
curl http://127.0.0.1:8000/api/health
```

## 安全边界

- 只在本机开发环境运行这个演示，不要直接暴露到公网。
- `CODEX_ALLOWED_ROOTS` 是后端工作目录边界；生产环境应为每个用户配置独立工作区。
- 上传附件只能写入当前工作区的 `.codex-uploads`，发送轮次时还会再次验证路径和文件是否存在。
- 生产环境还应增加病毒扫描、MIME 嗅探、租户配额、上传过期清理以及对象存储隔离。
- 保留 `workspace-write + on-request` 作为默认值，不要在不可信仓库上使用 `danger-full-access + never`。
- 生产化时还需要增加应用层身份认证、连接配额、审计日志、请求超时和进程资源隔离。

## 协议版本

App Server schema 会随 Codex CLI 版本演进。调试字段不一致时，应以本机 CLI 生成的 schema 为准：

```bash
codex app-server generate-json-schema --out ./schemas
codex app-server generate-ts --out ./schemas-ts
```

官方资料：[Codex App Server 文档](https://developers.openai.com/codex/app-server)。
