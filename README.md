# wjx

统一管理和共享各个子项目的多项目仓库。所有子项目直接放在根目录下，共用本仓库的 Git 版本管理，各自维护依赖、启动命令和使用文档。

## 项目索引

| 项目 | 用途 |
| --- | --- |
| [ads](./ads/) | 基于 Next.js 的领星 OpenAPI 转发网关，提供 API Key 鉴权和接口调试页面。 |
| [amazon-ad-ops](./amazon-ad-ops/) | 亚马逊广告智能运营，管理店铺、ASIN、关键词快照和结构化变更单。 |
| [excel-profit-sales-checker](./excel-profit-sales-checker/) | 校验 Excel 中利润与销售额的同比、环比，生成标红错误的结果工作簿。 |
| [sellersprite-keyword-agent](./sellersprite-keyword-agent/) | 卖家精灵 ASIN 关键词反查代理，包含 Chrome 扩展和报告输出。 |
| [workflow-console](./workflow-console/) | Codex 工作流控制台，支持会话管理、实时事件、审批和文件上传。 |

## 管理与共享

- 在 `wjx` 根目录统一执行 Git 提交、拉取和推送，克隆本仓库即可获得所有子项目。
- 进入各子项目目录安装依赖并运行；各项目保持独立，不要求统一技术栈。
- 新项目直接放在根目录，以项目名命名，并添加到上方索引，不嵌套独立的 `.git` 仓库。
- `.agents/skills/` 保存共享技能；依赖、虚拟环境、密钥和本地运行数据不纳入版本管理。
- Codex 相关三个子项目的启动入口见 [工程使用说明](./docs/codex-projects.md)。

## 使用 Excel 校验工具

```bash
cd excel-profit-sales-checker
npm install
npm run check:excel -- "产品1-利润与销售额分析.xlsx"
```

详细说明见 [项目 README](./excel-profit-sales-checker/README.md)。
