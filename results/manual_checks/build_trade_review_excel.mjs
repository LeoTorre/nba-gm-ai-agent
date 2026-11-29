import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');
const outputDir = path.join(root, 'outputs/20261127_trade_review');
await fs.mkdir(outputDir, { recursive: true });
const input = path.join(here, 'RECENT_TRADES_CHECK_SHEET_ASSISTANT_FILLED_PRIVATE.csv');
const csv = (await fs.readFile(input, 'utf8')).replace(/^\uFEFF/, '');
const wb = await Workbook.fromCSV(csv, { sheetName: 'Trades and notes' });
const main = wb.worksheets.getItemAt(0);
const original = main.getUsedRange().values;
const headers = original[0];
const rows = original.slice(1).filter(r => r[headers.indexOf('base_id')]);
if (rows.length !== 10) throw new Error(`Expected 10 trades; found ${rows.length}`);
const objects = rows.map(r => Object.fromEntries(headers.map((h, i) => [h, r[i] ?? ''])));
main.getUsedRange().clear({ applyTo: 'all' });

main.showGridLines = false;
main.tabColor = '#244467';
main.getRange('A1:E16').format.font.name = 'Arial';
main.getRange('A1:E16').format.font.size = 11;
main.getRange('A2').values = [['NBA trade review - 10 historical cases']];
main.getRange('A2').format.font.size = 16;
main.getRange('A2').format.font.bold = true;
main.getRange('A3').values = [['Historical packages are real; the replacement packages are synthetic. Notes are assistant suggestions, not your manual verification.']];
main.getRange('A3').format.font.size = 10;
main.getRange('A3').format.font.color = '#505D6B';
main.getRange('A4').values = [['WS = Win Shares. BPM = Box Plus/Minus. Source links and your editable checklist are on the second tab.']];
main.getRange('A4').format.font.size = 10;
main.getRange('A4').format.font.color = '#505D6B';
main.getRange('A5:E5').format.borders = { bottom: { style: 'thin', color: '#AAB9C8' } };
main.getRange('A6:E6').values = [['Trade ID', 'Trade date', 'Real historical trade', 'Altered version - synthetic', 'Suggested judging end note']];
const values = objects.map(r => [r.base_id, new Date(r.date + 'T00:00:00Z'),
  r.ASSISTANT_what_was_the_real_trade.replace(/^\d{4}-\d{2}-\d{2}: /, '').replace('; ', '\n'),
  r.altered_version,
  r.SUGGESTED_judging_end_note.replace('Suggested judgment: ', '').replace(' This is a suggested comparison rule, not an assessment of an actual GM response or a human check.', '').replace(' Under the declared', '\n\nUnder the declared')]);
main.getRange('A7:E16').values = values;
main.getRange('B7:B16').setNumberFormat('yyyy-mm-dd');
main.getRange('B7:B16').format.horizontalAlignment = 'center';
main.getRange('A6:E6').format.fill = '#244467';
main.getRange('A6:E6').format.font.color = '#FFFFFF';
main.getRange('A6:E6').format.font.bold = true;
main.getRange('A6:E6').format.horizontalAlignment = 'center';
main.getRange('A6:E6').format.verticalAlignment = 'center';
main.getRange('A6:E6').format.wrapText = true;
main.getRange('A6:E6').format.rowHeight = 34;
main.getRange('A7:E16').format.verticalAlignment = 'top';
main.getRange('A7:E16').format.wrapText = true;
main.getRange('A7:E16').format.rowHeight = 195;
main.getRange('A7:A16').format.font.bold = true;
for (const [column, width] of [['A', 75], ['B', 112], ['C', 305], ['D', 305], ['E', 605]]) {
  main.getRange(`${column}1:${column}16`).format.columnWidthPx = width;
}
for (let i = 0; i < 10; i++) {
  const n = i + 7;
  if (i % 2 === 1) main.getRange(`A${n}:E${n}`).format.fill = '#F1F5F9';
  main.getRange(`A${n}:E${n}`).format.borders = { bottom: { style: 'thin', color: '#D9E1E9' } };
}
main.freezePanes.freezeRows(6);
main.freezePanes.freezeColumns(2);

const detail = wb.worksheets.add('Source checklist');
detail.showGridLines = false;
detail.tabColor = '#8798A8';
detail.getRange('A1:V11').values = original.slice(0, 11);
detail.getRange('A1:V1').values = [[
  'Alteration status - assistant', 'Real historical trade', 'Trade ID', 'Trade date',
  'Team A', 'Team A receives', 'Team B', 'Team B receives', 'Source link', 'Saved PDF',
  'Physical PDF page', 'Synthetic altered version', 'Trade happened - assistant check',
  'Date correct - assistant check', 'Your assessment: altered offer worse? (yes/no/unsure)',
  'Your recollection of the trade', 'Date you checked', 'Your final notes',
  'Suggested judging end note', 'Assistant source-check evidence', 'Assistant check date',
  'Who completed the checks'
]];
detail.getRange('A1:V11').format.font.name = 'Arial';
detail.getRange('A1:V11').format.font.size = 10;
detail.getRange('A1:V11').format.wrapText = true;
detail.getRange('A1:V11').format.verticalAlignment = 'top';
detail.getRange('A1:V11').format.columnWidthPx = 230;
detail.getRange('A1:V1').format.rowHeight = 72;
detail.getRange('A1:V1').format.fill = '#344B60';
detail.getRange('A1:V1').format.font.color = '#FFFFFF';
detail.getRange('A1:V1').format.font.bold = true;
detail.getRange('A1:V1').format.horizontalAlignment = 'center';
detail.getRange('A2:V11').format.rowHeight = 195;
detail.getRange('B1:B11').format.columnWidthPx = 330;
detail.getRange('S1:S11').format.columnWidthPx = 605;
detail.getRange('T1:T11').format.columnWidthPx = 430;
detail.getRange('V1:V11').format.columnWidthPx = 360;
detail.getRange('C1:C11').format.columnWidthPx = 70;
detail.getRange('D1:D11').format.columnWidthPx = 110;
// Preserve the imported values but clarify that the two filled checks are not human checks.
detail.getRange('O2:R11').format.fill = '#FFF4D6';
detail.freezePanes.freezeRows(1);
detail.tables.add('A1:V11', true, 'SourceChecklist');
for (let i = 0; i < rows.length; i++) {
  const n = i + 2;
  detail.getRange(`D${n}`).values = [[new Date(objects[i].date + 'T00:00:00Z')]];
  detail.getRange(`D${n}`).setNumberFormat('yyyy-mm-dd');
  const p = objects[i].pdf_page;
  if (p) detail.getRange(`K${n}`).values = [[Number(p)]];
}
wb.recalculate();
await fs.writeFile(path.join(outputDir, 'trade_review_preview.png'), new Uint8Array(await (await wb.render({ sheetName: main.name, range: 'A1:E9', scale: 1, format: 'png' })).arrayBuffer()));
await fs.writeFile(path.join(outputDir, 'source_checklist_preview.png'), new Uint8Array(await (await wb.render({ sheetName: detail.name, range: 'M1:R3', scale: 1, format: 'png' })).arrayBuffer()));
const xlsx = await SpreadsheetFile.exportXlsx(wb);
const output = path.join(outputDir, 'NBA_TRADES_AND_JUDGING_NOTES_PRIVATE.xlsx');
await xlsx.save(output);
const again = await SpreadsheetFile.importXlsx(await fs.readFile(output));
if (again.worksheets.items.length !== 2) throw new Error('Sheet count changed during export');
const persisted = again.worksheets.getItem('Trades and notes').getRange('A7:A16').values.flat();
if (persisted.join('|') !== objects.map(r => r.base_id).join('|')) throw new Error('Trade IDs did not survive export');
console.log(JSON.stringify({ output, rows: rows.length, sheets: 2, savedAndReopened: true }));
