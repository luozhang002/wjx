#!/usr/bin/env node

const path = require('node:path');

const { DEFAULT_TOLERANCE, checkWorkbook } = require('../src/profitSalesChecker');

function printUsage() {
  console.log([
    '用法:',
    '  npm run check:excel -- <输入Excel路径> [输出Excel路径] [--tolerance=0.00005]',
    '',
    '示例:',
    '  npm run check:excel -- 产品1-利润与销售额分析.xlsx',
  ].join('\n'));
}

function parseArgs(argv) {
  const positional = [];
  let tolerance = DEFAULT_TOLERANCE;

  for (const arg of argv) {
    if (arg.startsWith('--tolerance=')) {
      tolerance = Number(arg.slice('--tolerance='.length));
      continue;
    }

    positional.push(arg);
  }

  if (!Number.isFinite(tolerance) || tolerance < 0) {
    throw new Error('tolerance 必须是非负数字');
  }

  return {
    inputPath: positional[0],
    outputPath: positional[1],
    tolerance,
  };
}

function buildDefaultOutputPath(inputPath) {
  const parsed = path.parse(inputPath);
  return path.join(parsed.dir, `${parsed.name}-校验结果${parsed.ext}`);
}

async function main() {
  const { inputPath, outputPath, tolerance } = parseArgs(process.argv.slice(2));

  if (!inputPath) {
    printUsage();
    process.exitCode = 1;
    return;
  }

  const resolvedInput = path.resolve(inputPath);
  const resolvedOutput = path.resolve(outputPath || buildDefaultOutputPath(inputPath));
  const issues = await checkWorkbook({
    inputPath: resolvedInput,
    outputPath: resolvedOutput,
    tolerance,
  });

  console.log(`校验完成：发现 ${issues.length} 个问题`);
  console.log(`结果文件：${resolvedOutput}`);

  if (issues.length > 0) {
    console.log('前 10 个问题：');
    for (const issue of issues.slice(0, 10)) {
      console.log(
        `${issue.sheetName} ${issue.cell} ${issue.product} ${issue.metric}${issue.ratioType}: 已填写 ${issue.actual}, 应为 ${issue.expected}`,
      );
    }
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
