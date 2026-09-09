const ExcelJS = require('exceljs');

const DEFAULT_TOLERANCE = 0.00005;
const ISSUE_FILL = {
  type: 'pattern',
  pattern: 'solid',
  fgColor: { argb: 'FFFFC7CE' },
};
const ISSUE_FONT = { color: { argb: 'FF9C0006' } };

function getCellNumber(cell) {
  const value = cell && cell.value;

  if (value === null || value === undefined || value === '') {
    return null;
  }

  if (typeof value === 'number') {
    return value;
  }

  if (typeof value === 'object' && Object.prototype.hasOwnProperty.call(value, 'result')) {
    return normalizeNumber(value.result);
  }

  return normalizeNumber(value);
}

function normalizeNumber(value) {
  if (value === null || value === undefined || value === '') {
    return null;
  }

  if (typeof value === 'number') {
    return Number.isFinite(value) ? value : null;
  }

  if (typeof value !== 'string') {
    return null;
  }

  const trimmed = value.trim();
  if (!trimmed) {
    return null;
  }

  const isPercent = trimmed.endsWith('%');
  const normalized = trimmed.replace(/%$/, '').replace(/,/g, '');
  const parsed = Number(normalized);

  if (!Number.isFinite(parsed)) {
    return null;
  }

  return isPercent ? parsed / 100 : parsed;
}

function calculateRatio(current, base) {
  if (base === 0) {
    return null;
  }

  return (current - base) / Math.abs(base);
}

function evaluateSupportedRatioFormula(worksheet, formula) {
  if (typeof formula !== 'string') {
    return null;
  }

  const match = formula.match(
    /^IF\(([A-Z]+\d+)=0,"基数为0",\(([A-Z]+\d+)-([A-Z]+\d+)\)\/ABS\(([A-Z]+\d+)\)\)$/i,
  );

  if (!match) {
    return null;
  }

  const [, zeroCheckRef, currentRef, baseRef, absRef] = match;
  if (baseRef.toUpperCase() !== absRef.toUpperCase()) {
    return null;
  }

  const zeroCheck = getCellNumber(worksheet.getCell(zeroCheckRef));
  const current = getCellNumber(worksheet.getCell(currentRef));
  const base = getCellNumber(worksheet.getCell(baseRef));

  if (zeroCheck === 0 || current === null || base === null || base === 0) {
    return null;
  }

  return (current - base) / Math.abs(base);
}

function isCloseEnough(actual, expected, tolerance) {
  return Math.abs(actual - expected) <= tolerance;
}

function discoverMetricConfigs(worksheet) {
  const configs = [];

  worksheet.getRow(1).eachCell({ includeEmpty: false }, (cell, columnNumber) => {
    if (cell.isMerged && cell.master.address !== cell.address) {
      return;
    }

    if (cell.value === '利润' || cell.value === '销售额') {
      configs.push({
        metric: cell.value,
        currentColumn: columnNumber,
        yoyBaseColumn: columnNumber + 1,
        momBaseColumn: columnNumber + 2,
        momColumn: columnNumber + 3,
        yoyColumn: columnNumber + 4,
      });
    }
  });

  return configs;
}

function excelSerialDateToDate(serial) {
  if (!Number.isInteger(serial) || serial <= 0) {
    return null;
  }

  const excelEpoch = Date.UTC(1899, 11, 30);
  return new Date(excelEpoch + serial * 24 * 60 * 60 * 1000);
}

function formatChineseMonth(date) {
  return `${date.getUTCFullYear()}年${date.getUTCMonth() + 1}月`;
}

function normalizeMetricHeaderDates(worksheet, metricConfigs = discoverMetricConfigs(worksheet)) {
  for (const config of metricConfigs) {
    for (const columnNumber of [
      config.currentColumn,
      config.yoyBaseColumn,
      config.momBaseColumn,
    ]) {
      const cell = worksheet.getCell(2, columnNumber);
      const date = typeof cell.value === 'number' ? excelSerialDateToDate(cell.value) : null;

      if (!date) {
        continue;
      }

      cell.value = formatChineseMonth(date);
      cell.numFmt = undefined;
    }
  }
}

function buildIssue({
  worksheet,
  rowNumber,
  product,
  metric,
  ratioType,
  actualColumn,
  current,
  base,
  actual,
  expected,
  reason,
}) {
  return {
    sheetName: worksheet.name,
    row: rowNumber,
    product,
    metric,
    ratioType,
    cell: worksheet.getCell(rowNumber, actualColumn).address,
    current,
    base,
    actual,
    expected,
    difference:
      actual === null || expected === null ? null : Number((actual - expected).toFixed(12)),
    reason,
  };
}

function validateRatio({
  worksheet,
  rowNumber,
  product,
  metric,
  ratioType,
  currentColumn,
  baseColumn,
  actualColumn,
  tolerance,
}) {
  const current = getCellNumber(worksheet.getCell(rowNumber, currentColumn));
  const base = getCellNumber(worksheet.getCell(rowNumber, baseColumn));
  const actualCell = worksheet.getCell(rowNumber, actualColumn);
  let actual = getCellNumber(actualCell);

  if (
    actual === null &&
    actualCell.value &&
    typeof actualCell.value === 'object' &&
    Object.prototype.hasOwnProperty.call(actualCell.value, 'formula')
  ) {
    actual = evaluateSupportedRatioFormula(worksheet, actualCell.value.formula);
  }

  if (current === null && base === null && actual === null) {
    return null;
  }

  if (current === null || base === null) {
    return buildIssue({
      worksheet,
      rowNumber,
      product,
      metric,
      ratioType,
      actualColumn,
      current,
      base,
      actual,
      expected: null,
      reason: '缺少本期或对比期数值，无法计算',
    });
  }

  const expected = calculateRatio(current, base);

  if (expected === null) {
    return buildIssue({
      worksheet,
      rowNumber,
      product,
      metric,
      ratioType,
      actualColumn,
      current,
      base,
      actual,
      expected,
      reason: '对比期为 0，无法计算比例',
    });
  }

  if (actual === null) {
    return buildIssue({
      worksheet,
      rowNumber,
      product,
      metric,
      ratioType,
      actualColumn,
      current,
      base,
      actual,
      expected,
      reason: '缺少已填写比例',
    });
  }

  if (isCloseEnough(actual, expected, tolerance)) {
    return null;
  }

  return buildIssue({
    worksheet,
    rowNumber,
    product,
    metric,
    ratioType,
    actualColumn,
    current,
    base,
    actual,
    expected,
    reason: '比例与公式计算结果不一致',
  });
}

function validateWorksheet(worksheet, options = {}) {
  const tolerance = options.tolerance ?? DEFAULT_TOLERANCE;
  const configs = options.metricConfigs ?? discoverMetricConfigs(worksheet);
  const issues = [];

  for (let rowNumber = 3; rowNumber <= worksheet.actualRowCount; rowNumber += 1) {
    const product = worksheet.getCell(rowNumber, 1).text || '';

    for (const config of configs) {
      const momIssue = validateRatio({
        worksheet,
        rowNumber,
        product,
        metric: config.metric,
        ratioType: '环比',
        currentColumn: config.currentColumn,
        baseColumn: config.momBaseColumn,
        actualColumn: config.momColumn,
        tolerance,
      });

      if (momIssue) {
        issues.push(momIssue);
      }

      const yoyIssue = validateRatio({
        worksheet,
        rowNumber,
        product,
        metric: config.metric,
        ratioType: '同比',
        currentColumn: config.currentColumn,
        baseColumn: config.yoyBaseColumn,
        actualColumn: config.yoyColumn,
        tolerance,
      });

      if (yoyIssue) {
        issues.push(yoyIssue);
      }
    }
  }

  return issues;
}

function formatPercent(value) {
  if (value === null || value === undefined) {
    return '';
  }

  return value;
}

function cloneStyle(style) {
  return JSON.parse(JSON.stringify(style || {}));
}

function markIssueCell(cell, issue) {
  cell.style = cloneStyle(cell.style);
  cell.fill = ISSUE_FILL;
  cell.font = { ...cell.font, ...ISSUE_FONT };
  cell.note = `校验不通过：${issue.reason}\n已填写：${formatPercent(issue.actual)}\n应为：${formatPercent(issue.expected)}`;
}

function annotateWorksheet(workbook, worksheet, issues) {
  for (const issue of issues) {
    const cell = worksheet.getCell(issue.cell);
    markIssueCell(cell, issue);
  }

  return writeSummarySheet(workbook, issues);
}

function annotateWorkbook(workbook, issues) {
  for (const issue of issues) {
    const worksheet = workbook.getWorksheet(issue.sheetName);
    if (!worksheet) {
      continue;
    }

    const cell = worksheet.getCell(issue.cell);
    markIssueCell(cell, issue);
  }

  return writeSummarySheet(workbook, issues);
}

function writeSummarySheet(workbook, issues) {
  const existingSummary = workbook.getWorksheet('校验结果');
  if (existingSummary) {
    workbook.removeWorksheet(existingSummary.id);
  }

  const summary = workbook.addWorksheet('校验结果');
  summary.columns = [
    { header: '工作表', key: 'sheetName', width: 16 },
    { header: '行号', key: 'row', width: 8 },
    { header: '产品', key: 'product', width: 18 },
    { header: '指标', key: 'metric', width: 12 },
    { header: '类型', key: 'ratioType', width: 10 },
    { header: '单元格', key: 'cell', width: 10 },
    { header: '已填写', key: 'actual', width: 14 },
    { header: '应为', key: 'expected', width: 14 },
    { header: '差异', key: 'difference', width: 14 },
    { header: '说明', key: 'reason', width: 32 },
  ];

  summary.getRow(1).font = { bold: true };

  for (const issue of issues) {
    summary.addRow({
      sheetName: issue.sheetName,
      row: issue.row,
      product: issue.product,
      metric: issue.metric,
      ratioType: issue.ratioType,
      cell: issue.cell,
      actual: issue.actual,
      expected: issue.expected,
      difference: issue.difference,
      reason: issue.reason,
    });
  }

  for (const columnKey of ['actual', 'expected', 'difference']) {
    summary.getColumn(columnKey).numFmt = '0.00%';
  }

  return summary;
}

async function checkWorkbook({ inputPath, outputPath, tolerance = DEFAULT_TOLERANCE }) {
  const workbook = new ExcelJS.Workbook();
  await workbook.xlsx.readFile(inputPath);

  const allIssues = [];
  for (const worksheet of workbook.worksheets) {
    if (worksheet.name === '校验结果') {
      continue;
    }

    normalizeMetricHeaderDates(worksheet);
    const issues = validateWorksheet(worksheet, { tolerance });
    allIssues.push(...issues);
  }

  annotateWorkbook(workbook, allIssues);
  await workbook.xlsx.writeFile(outputPath);

  return allIssues;
}

module.exports = {
  DEFAULT_TOLERANCE,
  annotateWorkbook,
  annotateWorksheet,
  calculateRatio,
  checkWorkbook,
  discoverMetricConfigs,
  normalizeMetricHeaderDates,
  validateWorksheet,
};
