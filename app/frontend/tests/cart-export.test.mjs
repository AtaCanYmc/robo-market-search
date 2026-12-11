import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseDelimitedBom } from '../src/cart/bom.ts';
import { buildCartCsv } from '../src/cart/export.ts';

const cartItem = (line_index, query, quantity, unitPrice, name = query, url = 'https://store.example/test') => ({
  line_index, query, quantity, price: quantity * unitPrice, product: { name, price: unitPrice, url },
});
const a = cartItem(0, 'CD74HC595M', 2, 20);
const b = cartItem(1, 'SN74HC595D', 3, 15);
const c = cartItem(2, 'SN74HC595D', 1, 15);
const lines = [
  { query: a.query, quantity: a.quantity, exact_mpn: true, originalQuery: 'SN74HC595D' },
  { query: b.query, quantity: b.quantity },
  { query: c.query, quantity: c.quantity },
];
const single = {
  store: 'Robotistan', items: [a, b, c], total_price: 100, shipping_cost: 0, total_with_shipping: 100,
};
const split = {
  groups: [
    { store: 'Robotistan', items: [a, c], subtotal: 55, shipping: 10, total: 65 },
    { store: 'Robolink', items: [b], subtotal: 45, shipping: 5, total: 50 },
  ],
  grand_total: 115,
};

const result = (recommended, total_cost) => ({
  success: true, recommended, total_cost, details: { cheapest_store: single, best_split: split },
});

test('exports the recommended single-store plan, the selected substitute, and distinct BOM rows', () => {
  const csv = buildCartCsv(result('single_store', 100), lines, 'tr');
  assert.ok(csv.startsWith('\uFEFF'));
  assert.ok(csv.endsWith('\r\n'));
  const table = parseDelimitedBom(csv);
  assert.equal(table.headers[4], 'Seçilen Alternatif (MPN)');
  assert.deepEqual(table.rows.map(({ cells }) => cells), [
    ['Ürün', 'Robotistan', '1', 'SN74HC595D', 'CD74HC595M', 'CD74HC595M', '2', a.product.url, '20.00', '40.00', '', ''],
    ['Ürün', 'Robotistan', '2', 'SN74HC595D', '', 'SN74HC595D', '3', b.product.url, '15.00', '45.00', '', ''],
    ['Ürün', 'Robotistan', '3', 'SN74HC595D', '', 'SN74HC595D', '1', c.product.url, '15.00', '15.00', '', ''],
    ['Mağaza Toplamı', 'Robotistan', '', '', '', '', '', '', '', '100.00', '0.00', '100.00'],
    ['Genel Toplam', '', '', '', '', '', '', '', '', '', '', '100.00'],
  ]);
});

test('groups a split plan by store and charges shipping once per store', () => {
  const response = result('split', 115);
  response.details.cheapest_store = null;
  const { rows } = parseDelimitedBom(buildCartCsv(response, lines, 'en'));
  assert.deepEqual(rows.map(({ cells }) => [cells[0], cells[1], cells[2], ...cells.slice(9)]), [
    ['Product', 'Robotistan', '1', '40.00', '', ''],
    ['Product', 'Robotistan', '3', '15.00', '', ''],
    ['Store Total', 'Robotistan', '', '55.00', '10.00', '65.00'],
    ['Product', 'Robolink', '2', '45.00', '', ''],
    ['Store Total', 'Robolink', '', '45.00', '5.00', '50.00'],
    ['Grand Total', '', '', '', '', '115.00'],
  ]);
});

test('keeps commas, quotes and line breaks and treats formula-like text as literal', () => {
  const name = 'Parça, "Röle"\r\nikinci satır';
  const url = 'https://store.example/path?q=a,b&name=%22%C3%B6%22';
  const response = result('single_store', 15);
  response.details.cheapest_store = {
    ...single, items: [cartItem(0, '  =1+1', 1, 15, name, url)], total_price: 15, total_with_shipping: 15,
  };
  const csv = buildCartCsv(response, [{ query: '  =1+1', quantity: 1 }], 'tr');
  const [row] = parseDelimitedBom(csv).rows;
  assert.equal(row.cells[3], "'  =1+1");
  assert.equal(row.cells[5], name);
  assert.equal(row.cells[7], url);
  assert.equal(row.cells.length, 12);
});

test('only exports a complete plan', () => {
  assert.equal(buildCartCsv(result(null, null), lines, 'tr'), null);
  assert.equal(buildCartCsv(result('single_store', 100), [], 'tr'), null);
});
