import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseDelimitedBom } from '../src/cart/bom.ts';
import { buildInventoryHistoryCsv, filterInventoryHistory } from '../src/cart/inventory-history.ts';

process.env.TZ = 'America/New_York';

const headers = ['Tarih (UTC)', 'Parça', 'İşlem', 'İşlem referansı', 'Mağaza', 'Sipariş', 'Önceki adet', 'Yeni adet'];
const labels = { manual: 'Manuel', receive: 'Teslimat', return: 'İade' };
const movement = (id, query, date, extra = {}) => ({
  id, query, recordedAt: new Date(date).getTime(), kind: 'manual', reference: id,
  previousQuantity: 1, newQuantity: 2, ...extra,
});

test('combines the normalized part with inclusive local calendar dates across a DST change', () => {
  const rows = [
    movement('next', 'ESP32', '2026-03-09T00:00:00'),
    movement('last', 'ESP32', '2026-03-08T23:59:59.999'),
    movement('variant', 'ESP32-S3', '2026-03-08T03:30:00'),
    movement('first', 'esp32', '2026-03-08T00:00:00'),
    movement('previous', 'ESP32', '2026-03-07T23:59:59.999'),
  ];
  const ids = (matched) => matched.map(({ id }) => id);
  assert.deepEqual(ids(filterInventoryHistory(rows, ' ESP32 ', '2026-03-08', '2026-03-08')), ['last', 'first']);
  assert.deepEqual(ids(filterInventoryHistory(rows, '', '', '2026-03-07')), ['previous']);
  assert.deepEqual(ids(filterInventoryHistory(rows, '', '2026-03-09', '')), ['next']);
  assert.deepEqual(ids(filterInventoryHistory(rows, '', '', '')), ids(rows));
  assert.deepEqual(filterInventoryHistory(rows, 'unrelated', '', ''), []);
});

test('invalid calendar dates and reversed intervals cannot be downloaded', () => {
  assert.equal(filterInventoryHistory([], '', '2026-03-09', '2026-03-08'), null);
  assert.equal(filterInventoryHistory([], '', '2026-02-30', ''), null);
  assert.equal(filterInventoryHistory([], '', '', 'not-a-date'), null);
});

test('CSV contains all filtered rows, independent of screen pagination, with correct references and balances', () => {
  const rows = Array.from({ length: 30 }, (_, index) => movement(`M-${index}`, 'Röle', '2026-03-08T12:00:00'));
  rows[0] = movement('receipt', 'Röle, "5V"', '2026-03-08T00:00:00', {
    kind: 'receive', reference: '=package', store: 'Robotistan', orderReference: 'PO,42',
  });
  rows[1] = movement('return', 'Röle', '2026-03-08T23:59:59', {
    kind: 'return', reference: 'RETURN-1', store: 'Robotistan', orderReference: 'PO,42', previousQuantity: 2, newQuantity: 0,
  });
  const filtered = filterInventoryHistory(rows, '', '2026-03-08', '2026-03-08');
  const csv = buildInventoryHistoryCsv(filtered, headers, labels);
  const table = parseDelimitedBom(csv);
  assert.ok(csv.startsWith('\uFEFF') && csv.endsWith('\r\n'));
  assert.deepEqual(table.headers, headers);
  assert.equal(table.rows.length, 30);
  assert.deepEqual(table.rows[0].cells, [
    '2026-03-08T05:00:00.000Z', 'Röle, "5V"', 'Teslimat', "'=package", 'Robotistan', 'PO,42', '1', '2',
  ]);
  assert.deepEqual(table.rows[1].cells.slice(2), ['İade', 'RETURN-1', 'Robotistan', 'PO,42', '2', '0']);
  assert.deepEqual(table.rows[29].cells.slice(2), ['Manuel', 'M-29', '', '', '1', '2']);
});
