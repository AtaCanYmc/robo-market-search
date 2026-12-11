import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseDelimitedBom } from '../src/cart/bom.ts';
import { buildCartCsv } from '../src/cart/export.ts';
import { allocateInventory, INVENTORY_KEY, readInventory, removeInventoryEntry, saveInventoryEntry } from '../src/cart/inventory.ts';
import { cartRequestItems } from '../src/cart/projects.ts';

class MemoryStorage {
  data = new Map();
  failed = false;
  getItem(key) { return this.data.get(key) ?? null; }
  setItem(key, value) {
    if (this.failed) throw new Error('storage quota');
    this.data.set(key, value);
  }
}

const part = (id, query, quantity, options = {}) => Object.freeze({ id, query, quantity, ...options });

test('persists inventory edits and removes the same normalized part', () => {
  const storage = new MemoryStorage();
  saveInventoryEntry(storage, { query: '  10K   DİRENÇ ', quantity: 4 });
  saveInventoryEntry(storage, { query: '10k direnç', quantity: 6 });
  assert.deepEqual(readInventory(storage), [{ query: '10k direnç', quantity: 6 }]);
  assert.deepEqual(removeInventoryEntry(storage, '10K DİRENÇ'), []);
  assert.deepEqual(readInventory(storage), []);
});

test('rejects invalid entries and failed writes without overwriting prior quantities', () => {
  const storage = new MemoryStorage();
  saveInventoryEntry(storage, { query: 'SN74HC595D', quantity: 3 });
  for (const input of [
    { query: '', quantity: 1 }, { query: 'X', quantity: 0 }, { query: 'X', quantity: 1.5 },
    { query: 'X', quantity: 1_000_001 }, { query: 'X', quantity: '3' },
  ]) assert.throws(() => saveInventoryEntry(storage, input));
  storage.failed = true;
  assert.throws(() => saveInventoryEntry(storage, { query: 'SN74HC595D', quantity: 1 }), /storage quota/);
  assert.deepEqual(readInventory(storage), [{ query: 'SN74HC595D', quantity: 3 }]);
  storage.failed = false;
  storage.setItem(INVENTORY_KEY, '["invalid"]');
  assert.throws(() => readInventory(storage));
});

test('deducts partial stock once across duplicate lines and leaves inputs intact', () => {
  const rows = [part('u1', ' SN74HC595D ', 2), part('u2', 'sn74hc595d', 3), part('u3', 'SN74HC595D', 1)];
  const stock = [Object.freeze({ query: 'SN74HC595D', quantity: 4 })];
  const plan = allocateInventory(rows, stock);

  assert.deepEqual(plan.covered, [2, 2, 0]);
  assert.deepEqual(plan.purchases.map(({ id, quantity, bomIndex }) => [id, quantity, bomIndex]), [['u2', 1, 1], ['u3', 1, 2]]);
  assert.deepEqual(allocateInventory(rows, stock), plan);
  assert.equal(stock[0].quantity, 4);
  assert.equal(rows[1].quantity, 3);
});

test('keeps package variants separate and matches the selected MPN rather than the old part', () => {
  const replaced = part('u1', 'CD74HC595M', 4, { exact_mpn: true, originalQuery: 'SN74HC595D' });
  const rows = [replaced, part('u2', 'SN74HC595DW', 1)];
  const stock = [{ query: 'SN74HC595D', quantity: 100 }, { query: 'CD74HC595M', quantity: 1 }];
  const { covered, purchases } = allocateInventory(rows, stock);

  assert.deepEqual(covered, [1, 0]);
  assert.deepEqual(cartRequestItems(purchases), [
    { query: 'CD74HC595M', quantity: 3, exact_mpn: true },
    { query: 'SN74HC595DW', quantity: 1, exact_mpn: undefined },
  ]);
});

test('produces no purchase lines for a fully covered BOM', () => {
  const rows = [part('u1', 'X', 1), part('u2', 'X', 2), part('u3', 'Y', 3)];
  const plan = allocateInventory(rows, [{ query: 'X', quantity: 4 }, { query: 'Y', quantity: 3 }]);
  assert.deepEqual(plan, { covered: [1, 2, 3], purchases: [] });
});

test('purchase CSV preserves original BOM positions and excludes covered quantities', () => {
  const rows = [part('u1', 'ESP32', 2), part('u2', 'SN74HC595D', 4)];
  const { purchases } = allocateInventory(rows, [{ query: 'ESP32', quantity: 2 }, { query: 'SN74HC595D', quantity: 1 }]);
  const store = {
    store: 'Robotistan', total_price: 45, shipping_cost: 10, total_with_shipping: 55,
    items: [{
      ...purchases[0], line_index: 0, price: 45,
      product: { name: 'SN74HC595D', price: 15, url: 'https://store.example/snhc' },
    }],
  };
  const result = { success: true, recommended: 'single_store', total_cost: 55, details: { cheapest_store: store } };
  const [line, summary, total] = parseDelimitedBom(buildCartCsv(result, purchases, 'tr')).rows.map(({ cells }) => cells);

  assert.deepEqual([line[2], line[3], line[6]], ['2', 'SN74HC595D', '3']);
  assert.deepEqual(summary.slice(9), ['45.00', '10.00', '55.00']);
  assert.equal(total[11], '55.00');
});
