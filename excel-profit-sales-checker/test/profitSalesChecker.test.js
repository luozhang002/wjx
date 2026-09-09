const assert = require('node:assert/strict');
const test = require('node:test');
const ExcelJS = require('exceljs');

const {
  annotateWorksheet,
  calculateRatio,
  normalizeMetricHeaderDates,
  validateWorksheet,
} = require('../src/profitSalesChecker');

function buildWorkbook(rows) {
  const workbook = new ExcelJS.Workbook();
  const worksheet = workbook.addWorksheet('数据');

  worksheet.mergeCells('B1:F1');
  worksheet.mergeCells('G1:K1');
  worksheet.getCell('B1').value = '利润';
  worksheet.getCell('G1').value = '销售额';

  worksheet.getRow(2).values = [
    undefined,
    '2026年5月',
    '2025年5月',
    '2026年4月',
    '环比',
    '同比',
    '2026年5月',
    '2025年5月',
    '2026年4月',
    '环比',
    '同比',
  ];

  rows.forEach((row, index) => {
    worksheet.getRow(index + 3).values = row;
  });

  return workbook;
}

test('calculateRatio uses (current - base) / base', () => {
  assert.equal(calculateRatio(50000, 30000), 0.6666666666666666);
  assert.equal(calculateRatio(50000, 58000), -0.13793103448275862);
});

test('calculateRatio uses the absolute base for negative comparison periods', () => {
  assert.equal(calculateRatio(-5532.47, -11369.24), 0.5133826007719073);
});

test('validateWorksheet reports incorrect profit and sales ratios', () => {
  const workbook = buildWorkbook([
    [
      '产品1',
      50000,
      58000,
      30000,
      0.5,
      -0.13793103448275862,
      2358905.14,
      3407312.16,
      1618337.99,
      0.457609692521647,
      -0.2,
    ],
  ]);

  const issues = validateWorksheet(workbook.getWorksheet('数据'));

  assert.deepEqual(
    issues.map((issue) => ({
      cell: issue.cell,
      metric: issue.metric,
      ratioType: issue.ratioType,
    })),
    [
      { cell: 'E3', metric: '利润', ratioType: '环比' },
      { cell: 'K3', metric: '销售额', ratioType: '同比' },
    ],
  );
});

test('validateWorksheet evaluates supported ratio formulas without cached results', () => {
  const workbook = buildWorkbook([
    [
      '产品2',
      30000,
      58000,
      30000,
      { formula: 'IF(B3=0,"基数为0",(B3-D3)/ABS(D3))' },
      -0.482758620689655,
      2358905.14,
      3407312.16,
      1618337.99,
      0.457609692521647,
      -0.307693269876394,
    ],
  ]);

  const issues = validateWorksheet(workbook.getWorksheet('数据'));

  assert.equal(issues.some((issue) => issue.cell === 'E3'), false);
});

test('validateWorksheet reports 0.01 percent when expected ratio rounds to 0.00 percent', () => {
  const workbook = buildWorkbook([
    [
      '产品2',
      30000,
      58000,
      30000,
      0.0001,
      -0.482758620689655,
      2358905.14,
      3407312.16,
      1618337.99,
      0.457609692521647,
      -0.307693269876394,
    ],
  ]);

  const issues = validateWorksheet(workbook.getWorksheet('数据'));

  assert.deepEqual(
    issues.map((issue) => ({
      cell: issue.cell,
      metric: issue.metric,
      ratioType: issue.ratioType,
    })),
    [{ cell: 'E3', metric: '利润', ratioType: '环比' }],
  );
});

test('annotateWorksheet highlights issue cells and adds a summary sheet', () => {
  const workbook = buildWorkbook([
    [
      '产品1',
      50000,
      58000,
      30000,
      0.5,
      -0.13793103448275862,
      2358905.14,
      3407312.16,
      1618337.99,
      0.457609692521647,
      -0.2,
    ],
  ]);
  const worksheet = workbook.getWorksheet('数据');
  const issues = validateWorksheet(worksheet);

  annotateWorksheet(workbook, worksheet, issues);

  assert.equal(worksheet.getCell('E3').fill.fgColor.argb, 'FFFFC7CE');
  assert.equal(worksheet.getCell('K3').fill.fgColor.argb, 'FFFFC7CE');
  assert.ok(workbook.getWorksheet('校验结果'));
});

test('annotateWorksheet does not highlight cells that share the same original style', () => {
  const workbook = buildWorkbook([
    [
      '产品1',
      50000,
      58000,
      30000,
      0.6666666666666666,
      -0.13793103448275862,
      2358905.14,
      3407312.16,
      1618337.99,
      0.457609692521647,
      -0.307693269876394,
    ],
    [
      '产品2',
      50000,
      50000,
      50000,
      0,
      0,
      100,
      100,
      100,
      0,
      0,
    ],
  ]);
  const worksheet = workbook.getWorksheet('数据');
  const sharedStyle = { numFmt: '0.00%' };
  worksheet.getCell('E3').style = sharedStyle;
  worksheet.getCell('E4').style = sharedStyle;
  const issues = [{
    sheetName: '数据',
    row: 4,
    product: '产品2',
    metric: '利润',
    ratioType: '环比',
    cell: 'E4',
    actual: 0.1,
    expected: 0,
    difference: 0.1,
    reason: '比例与公式计算结果不一致',
  }];

  annotateWorksheet(workbook, worksheet, issues);

  assert.equal(worksheet.getCell('E4').fill.fgColor.argb, 'FFFFC7CE');
  assert.notEqual(worksheet.getCell('E3').fill?.fgColor?.argb, 'FFFFC7CE');
});

test('normalizeMetricHeaderDates converts Excel serial month headers to readable text', () => {
  const workbook = buildWorkbook([]);
  const worksheet = workbook.getWorksheet('数据');
  worksheet.getCell('B2').value = 46143;
  worksheet.getCell('C2').value = 45778;
  worksheet.getCell('D2').value = 46113;
  worksheet.getCell('G2').value = 46143;

  normalizeMetricHeaderDates(worksheet);

  assert.equal(worksheet.getCell('B2').value, '2026年5月');
  assert.equal(worksheet.getCell('C2').value, '2025年5月');
  assert.equal(worksheet.getCell('D2').value, '2026年4月');
  assert.equal(worksheet.getCell('G2').value, '2026年5月');
});
