# Codex App Server 工程集合

这个仓库用于集中管理多个基于 Codex App Server 的独立工程。每个工程使用一个顶层文件夹，工程自己的代码、依赖配置、测试脚本和使用说明都放在对应目录内。

## 工程目录

| 工程 | 说明 | 技术栈 |
| --- | --- | --- |
| [`workflow-console`](../workflow-console/) | Codex 工作流控制台，支持会话管理、实时事件、审批和文件上传 | FastAPI、React、Vite、Codex App Server |
| [`sellersprite-keyword-agent`](../sellersprite-keyword-agent/) | 卖家精灵 ASIN 关键词反查代理，通过本地扩展复用日常 Chrome 登录态，支持动态工具、分页提取和报告输出；含[架构文档](../sellersprite-keyword-agent/docs/ARCHITECTURE.md)和[详细设计](../sellersprite-keyword-agent/docs/DESIGN.md) | FastAPI、React、Chrome Extension、Playwright、Codex App Server |
| [`amazon-ad-ops`](../amazon-ad-ops/) | 亚马逊广告智能运营产品，统一店铺、ASIN、经济参数、关键词快照与结构化变更单，逐步接入领星执行和持续效果观察 | FastAPI、SQLAlchemy、React、Vite、PostgreSQL |

## 启动工作流控制台

```bash
cd workflow-console
make setup
make dev
```

打开 [http://127.0.0.1:5173](http://127.0.0.1:5173)。详细配置、协议和安全说明请查看 [`workflow-console/README.md`](../workflow-console/README.md)。

## 启动卖家精灵关键词代理

```bash
cd sellersprite-keyword-agent
make setup
make dev
```

打开 [http://127.0.0.1:5174](http://127.0.0.1:5174)。首次使用需要在日常 Chrome 中加载工程自带的 Manifest V3 扩展；扩展直接复用该 Chrome 已有的卖家精灵登录态。完整安装步骤、权限边界与 Linux 部署说明请查看 [`sellersprite-keyword-agent/README.md`](../sellersprite-keyword-agent/README.md)。

## 启动广告智能运营系统

```bash
cd amazon-ad-ops
make setup
make dev
```

打开 [http://127.0.0.1:5175](http://127.0.0.1:5175)。后端监听 `http://127.0.0.1:8002`，当前首批能力包括店铺/ASIN 接入、经济参数、卖家精灵 JSON 导入、数据健康度和结构化 ChangeSet。

## 新增工程约定

- 每个工程直接建立在仓库根目录下，与 `workflow-console` 并列。
- 每个工程维护自己的 `README.md`、依赖配置、启动命令和测试。
- 虚拟环境、依赖目录、构建产物、上传文件和运行时状态由根目录 `.gitignore` 统一忽略。
- 工程之间不要依赖彼此的临时文件；需要复用的代码应提取为明确的共享包。
