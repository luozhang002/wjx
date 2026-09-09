# wjx

多项目仓库，每个项目放在独立子目录中。

## 项目索引

| 项目 | 用途 |
| --- | --- |
| [ads](./ads/) | 基于 Next.js 的领星 OpenAPI 转发网关，提供 API Key 鉴权和接口调试页面。 |
| [excel-profit-sales-checker](./excel-profit-sales-checker/) | 校验 Excel 中利润与销售额的同比、环比，生成标红错误的结果工作簿。 |

## 使用 Excel 校验工具

```bash
cd excel-profit-sales-checker
npm install
npm run check:excel -- "产品1-利润与销售额分析.xlsx"
```

详细说明见 [项目 README](./excel-profit-sales-checker/README.md)。
