import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseDelimitedBom } from '../src/cart/bom.ts';
import { buildCartCsv } from '../src/cart/export.ts';
import {
  allocateInventory, applyDeliveryLineOperation, INVENTORY_KEY, readInventory, readInventoryState, registerDelivery, deliveredQuantity, deliveryLineBalance,
  removeInventoryEntry, saveInventoryEntry, withInventoryWrite,
} from '../src/cart/inventory.ts';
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

const receiveDeliveryLine = (storage, store, order, line, reference, quantity) =>
  applyDeliveryLineOperation(storage, store, order, line, { kind: 'receive', reference, quantity });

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

test('only confirmation adds the purchased quantities and it preserves existing inventory', () => {
  const storage = new MemoryStorage();
  storage.setItem(INVENTORY_KEY, JSON.stringify([{ query: 'CD74HC595M', quantity: 4 }]));
  const lines = [
    { query: 'CD74HC595M', title: 'CD74HC595M96 SOIC-16', quantity: 2 },
    { query: 'cd74hc595m', title: 'CD74HC595M96 SOIC-16', quantity: 3 },
    { query: 'SN74HC595D', title: 'SN74HC595DR SOIC-16', quantity: 1 },
  ];
  assert.equal(registerDelivery(storage, 'Robotistan', 'ORD-01', lines), 'registered');
  assert.equal(readInventoryState(storage).deliveries[0].receivedAt, null);
  assert.deepEqual(readInventory(storage), [{ query: 'CD74HC595M', quantity: 4 }]);
  for (const [index, line] of lines.entries()) {
    assert.equal(receiveDeliveryLine(storage, 'robotistan', ' ord-01 ', index, 'PACK-01', line.quantity), 'received');
  }
  assert.equal(receiveDeliveryLine(storage, 'Robotistan', 'ORD-01', 0, 'pack-01', 2), 'already_received');
  assert.equal(registerDelivery(storage, 'Robotistan', 'ord-01', [lines[0]]), 'already_registered');

  const restored = readInventoryState(storage);
  assert.equal(restored.deliveries.length, 1);
  assert.equal(restored.deliveries[0].lines.length, 3);
  assert.ok(restored.deliveries[0].receivedAt);
  assert.deepEqual(restored.entries, [
    { query: 'CD74HC595M', quantity: 9 },
    { query: 'SN74HC595D', quantity: 1 },
  ]);
});

test('stores can independently receive the same order number and identical items can be reordered', () => {
  const storage = new MemoryStorage();
  const lines = [{ query: 'X', title: 'Part X', quantity: 2 }];
  registerDelivery(storage, 'Robotistan', '1', lines);
  registerDelivery(storage, 'Robolink', '1', lines);
  registerDelivery(storage, 'Robolink', '2', lines);

  assert.equal(receiveDeliveryLine(storage, 'Robolink', '1', 0, 'PKG', 2), 'received');
  assert.equal(readInventory(storage)[0].quantity, 2);
  assert.equal(readInventoryState(storage).deliveries.filter(({ receivedAt }) => receivedAt === null).length, 2);
  receiveDeliveryLine(storage, 'Robotistan', '1', 0, 'PKG', 2);
  receiveDeliveryLine(storage, 'Robolink', '2', 0, 'PKG', 2);
  assert.equal(readInventory(storage)[0].quantity, 6);
});

test('an inventory edit does not erase the receipt marker', () => {
  const storage = new MemoryStorage();
  registerDelivery(storage, 'Robotistan', '1', [{ query: 'X', title: 'X', quantity: 2 }]);
  receiveDeliveryLine(storage, 'Robotistan', '1', 0, 'PKG', 2);
  saveInventoryEntry(storage, { query: 'X', quantity: 1 });
  removeInventoryEntry(storage, 'X');

  assert.equal(receiveDeliveryLine(storage, 'Robotistan', '1', 0, 'PKG', 2), 'already_received');
  assert.deepEqual(readInventory(storage), []);
});

test('storage failure rolls back both the inventory addition and the receipt marker', () => {
  const storage = new MemoryStorage();
  registerDelivery(storage, 'Robotistan', '1', [{ query: 'X', title: 'Part X', quantity: 2 }]);

  storage.failed = true;
  assert.throws(() => receiveDeliveryLine(storage, 'Robotistan', '1', 0, 'PKG', 2), /storage quota/);
  assert.deepEqual(readInventoryState(storage).entries, []);
  assert.equal(readInventoryState(storage).deliveries[0].receivedAt, null);
  storage.failed = false;
  assert.equal(receiveDeliveryLine(storage, 'Robotistan', '1', 0, 'PKG', 2), 'received');
  assert.equal(readInventory(storage)[0].quantity, 2);
});

test('quantity overflow leaves the receipt and line balances unchanged', () => {
  const storage = new MemoryStorage();
  saveInventoryEntry(storage, { query: 'X', quantity: 1_000_000 });
  registerDelivery(storage, 'Robotistan', '1', [
    { query: 'Y', title: 'Part Y', quantity: 2 },
    { query: 'X', title: 'Part X', quantity: 1 },
  ]);

  assert.throws(() => receiveDeliveryLine(storage, 'Robotistan', '1', 1, 'PKG', 1), /quantity limit/);
  assert.deepEqual(readInventory(storage), [{ query: 'X', quantity: 1_000_000 }]);
  assert.equal(readInventoryState(storage).deliveries[0].receivedAt, null);
});

test('two concurrent confirmations go through the same inventory lock', async (context) => {
  const storage = new MemoryStorage();
  registerDelivery(storage, 'Robotistan', '1', [{ query: 'X', title: 'Part X', quantity: 7 }]);
  let queue = Promise.resolve();
  const requests = [];
  const original = Object.getOwnPropertyDescriptor(navigator, 'locks');
  context.after(() => {
    if (original) Object.defineProperty(navigator, 'locks', original);
    else delete navigator.locks;
  });
  Object.defineProperty(navigator, 'locks', { configurable: true, value: {
    request(name, action) {
      requests.push(name);
      const work = queue.then(action);
      queue = work.catch(() => {});
      return work;
    },
  } });
  const confirm = () => withInventoryWrite(() => receiveDeliveryLine(storage, 'Robotistan', '1', 0, 'PKG', 4), true);

  assert.deepEqual(await Promise.all([confirm(), confirm()]), ['received', 'already_received']);
  assert.deepEqual(requests, [INVENTORY_KEY, INVENTORY_KEY]);
  assert.equal(readInventory(storage)[0].quantity, 4);

  const cancel = (reference) => withInventoryWrite(() =>
    applyDeliveryLineOperation(storage, 'Robotistan', '1', 0, { kind: 'cancel', reference, quantity: 2 }), true);
  assert.deepEqual(await Promise.all([cancel('C-1'), cancel('C-2')]), ['cancelled', 'exceeds_remaining']);

  const returnUnits = (reference) => withInventoryWrite(() =>
    applyDeliveryLineOperation(storage, 'Robotistan', '1', 0, { kind: 'return', reference, quantity: 3 }), true);
  assert.deepEqual(await Promise.all([returnUnits('R-1'), returnUnits('R-2')]), ['returned', 'exceeds_returnable']);
  assert.equal(readInventory(storage)[0].quantity, 1);
});

test('applies partial receipts per line and completes only after every ordered unit arrives', () => {
  const storage = new MemoryStorage();
  const lines = [
    { query: 'CD74HC595M', title: 'CD74HC595M96 SOIC-16', quantity: 5 },
    { query: 'CD74HC595M', title: 'CD74HC595M96 SOIC-16', quantity: 2 },
  ];
  registerDelivery(storage, 'Robotistan', 'ORD-10', lines);
  assert.equal(receiveDeliveryLine(storage, 'Robotistan', 'ORD-10', 0, 'PACK-1', 2), 'received');
  assert.equal(receiveDeliveryLine(storage, 'Robotistan', 'ORD-10', 0, ' pack-1 ', 1), 'already_received');
  assert.equal(receiveDeliveryLine(storage, 'Robotistan', 'ORD-10', 0, 'PACK-2', 4), 'exceeds_remaining');

  let { deliveries: [order], entries } = readInventoryState(storage);
  assert.equal(order.receivedAt, null);
  assert.deepEqual(order.lines.map((line) => deliveredQuantity(order, line)), [2, 0]);
  assert.equal(entries[0].quantity, 2);
  assert.equal(order.lines[0].receipts.length, 1);

  assert.equal(receiveDeliveryLine(storage, 'Robotistan', 'ORD-10', 1, 'PACK-1', 2), 'received');
  assert.equal(receiveDeliveryLine(storage, 'Robotistan', 'ORD-10', 0, 'PACK-2', 3), 'received');
  ({ deliveries: [order], entries } = readInventoryState(storage));
  assert.ok(order.receivedAt);
  assert.deepEqual(order.lines.map((line) => deliveredQuantity(order, line)), [5, 2]);
  assert.equal(entries[0].quantity, 7);
  assert.equal(receiveDeliveryLine(storage, 'Robotistan', 'ORD-10', 0, 'PACK-3', 1), 'exceeds_remaining');
});

test('old completed orders remain completed without replaying inventory', () => {
  const storage = new MemoryStorage();
  storage.setItem(INVENTORY_KEY, JSON.stringify({
    entries: [],
    deliveries: [{
      store: 'Robotistan', reference: 'LEGACY', receivedAt: 123,
      lines: [{ query: 'X', title: 'X', quantity: 3 }],
    }],
  }));
  const order = readInventoryState(storage).deliveries[0];
  assert.equal(deliveredQuantity(order, order.lines[0]), 3);
  assert.equal(receiveDeliveryLine(storage, 'Robotistan', 'LEGACY', 0, 'EXTRA', 1), 'exceeds_remaining');
  assert.deepEqual(readInventory(storage), []);
});

test('invalid quantities and unknown lines are rejected before updating inventory', () => {
  const storage = new MemoryStorage();
  registerDelivery(storage, 'Robotistan', 'ID', [{ query: 'X', title: 'X', quantity: 3 }]);
  for (const quantity of [0, -1, 1.5, NaN]) {
    assert.throws(() => receiveDeliveryLine(storage, 'Robotistan', 'ID', 0, 'A', quantity), /Invalid operation/);
  }
  assert.throws(() => receiveDeliveryLine(storage, 'Robotistan', 'ID', 0, '  ', 1), /Invalid operation/);
  assert.throws(() => receiveDeliveryLine(storage, 'Robotistan', 'ID', 1, 'A', 1), /Unknown delivery line/);
  assert.deepEqual(readInventory(storage), []);
});

const adjust = (storage, kind, reference, quantity, line = 0) =>
  applyDeliveryLineOperation(storage, 'Robotistan', 'ADJUST', line, { kind, reference, quantity });

test('cancellation consumes only the outstanding amount and does not touch inventory', () => {
  const storage = new MemoryStorage();
  registerDelivery(storage, 'Robotistan', 'ADJUST', [{ query: 'X', title: 'Part X', quantity: 5 }]);
  assert.equal(adjust(storage, 'receive', 'PKG-1', 2), 'received');
  assert.equal(adjust(storage, 'cancel', 'C-01', 2), 'cancelled');
  assert.equal(adjust(storage, 'cancel', ' c-01 ', 1), 'already_adjusted');
  assert.equal(adjust(storage, 'cancel', 'C-02', 2), 'exceeds_remaining');
  assert.equal(adjust(storage, 'receive', 'PKG-2', 2), 'exceeds_remaining');
  let order = readInventoryState(storage).deliveries[0];
  assert.deepEqual(deliveryLineBalance(order, order.lines[0]), {
    received: 2, cancelled: 2, returned: 0, remaining: 1, returnable: 2,
  });
  assert.deepEqual(readInventory(storage), [{ query: 'X', quantity: 2 }]);

  assert.equal(adjust(storage, 'cancel', 'C-02', 1), 'cancelled');
  order = readInventoryState(storage).deliveries[0];
  assert.equal(order.receivedAt, null);
  assert.equal(deliveryLineBalance(order, order.lines[0]).remaining, 0);
  assert.equal(adjust(storage, 'receive', 'PKG-3', 1), 'exceeds_remaining');
  assert.equal(readInventory(storage)[0].quantity, 2);
});

test('return is bounded by both the delivered line balance and the current shared inventory', () => {
  const storage = new MemoryStorage();
  registerDelivery(storage, 'Robotistan', 'ADJUST', [
    { query: 'X', title: 'Part X', quantity: 3 },
    { query: 'X', title: 'Part X', quantity: 2 },
  ]);
  adjust(storage, 'receive', 'PKG-1', 3);
  adjust(storage, 'receive', 'PKG-1', 2, 1);
  assert.equal(adjust(storage, 'return', 'R-01', 4), 'exceeds_returnable');
  assert.equal(adjust(storage, 'return', 'R-01', 2), 'returned');
  assert.equal(adjust(storage, 'return', 'r-01', 1), 'already_adjusted');
  assert.equal(adjust(storage, 'return', 'R-02', 2), 'exceeds_returnable');
  assert.equal(adjust(storage, 'return', 'R-01', 1, 1), 'returned');

  saveInventoryEntry(storage, { query: 'X', quantity: 1 });
  assert.equal(adjust(storage, 'return', 'R-02', 1), 'returned');
  assert.deepEqual(readInventory(storage), []);
  assert.equal(adjust(storage, 'return', 'R-02', 1, 1), 'insufficient_inventory');
  const { deliveries: [order] } = readInventoryState(storage);
  assert.deepEqual(deliveryLineBalance(order, order.lines[0]), {
    received: 3, cancelled: 0, returned: 3, remaining: 0, returnable: 0,
  });
  assert.equal(deliveryLineBalance(order, order.lines[1]).returnable, 1);
  assert.ok(order.receivedAt);
});

test('failed cancellation or return writes leave both the order and stock unchanged', () => {
  const storage = new MemoryStorage();
  registerDelivery(storage, 'Robotistan', 'ADJUST', [{ query: 'X', title: 'X', quantity: 4 }]);
  adjust(storage, 'receive', 'PKG', 2);
  const before = readInventoryState(storage);
  storage.failed = true;
  assert.throws(() => adjust(storage, 'cancel', 'C-1', 1), /storage quota/);
  assert.throws(() => adjust(storage, 'return', 'R-1', 1), /storage quota/);
  assert.deepEqual(readInventoryState(storage), before);
  storage.failed = false;
  assert.equal(adjust(storage, 'return', 'R-1', 1), 'returned');
  assert.equal(readInventory(storage)[0].quantity, 1);
});

test('previously completed orders support returns without replaying delivery', () => {
  const storage = new MemoryStorage();
  storage.setItem(INVENTORY_KEY, JSON.stringify({
    entries: [{ query: 'X', quantity: 3 }],
    deliveries: [{ store: 'Robotistan', reference: 'ADJUST', receivedAt: 123, lines: [{ query: 'X', title: 'X', quantity: 3 }] }],
  }));
  assert.equal(adjust(storage, 'cancel', 'C', 1), 'exceeds_remaining');
  assert.equal(adjust(storage, 'return', 'R', 2), 'returned');
  assert.equal(readInventory(storage)[0].quantity, 1);
  assert.equal(readInventoryState(storage).deliveries[0].receivedAt, 123);
});

test('logs manual additions, corrections and removal with distinct references and balances', (context) => {
  const clock = context.mock.method(Date, 'now', () => 1_700_000_000_000);
  const storage = new MemoryStorage();
  saveInventoryEntry(storage, { query: 'ESP32', quantity: 4 });
  clock.mock.mockImplementation(() => 1_700_000_001_000);
  saveInventoryEntry(storage, { query: 'esp32', quantity: 2 });
  saveInventoryEntry(storage, { query: 'esp32', quantity: 2 });
  clock.mock.mockImplementation(() => 1_700_000_002_000);
  removeInventoryEntry(storage, 'ESP32');
  removeInventoryEntry(storage, 'ESP32');

  const movements = readInventoryState(storage).movements;
  assert.deepEqual(movements.map(({ kind, previousQuantity, newQuantity, recordedAt }) => [
    kind, previousQuantity, newQuantity, recordedAt,
  ]), [
    ['manual', 2, 0, 1_700_000_002_000],
    ['manual', 4, 2, 1_700_000_001_000],
    ['manual', 0, 4, 1_700_000_000_000],
  ]);
  assert.equal(new Set(movements.map(({ reference }) => reference)).size, 3);
  assert.ok(movements.every(({ reference }) => reference.startsWith('M-')));
});

test('logs successful receipt and return only, using their actual order and operation references', () => {
  const storage = new MemoryStorage();
  saveInventoryEntry(storage, { query: 'X', quantity: 4 });
  registerDelivery(storage, 'Robotistan', 'ADJUST', [{ query: 'x', title: 'Part X', quantity: 5 }]);

  assert.equal(adjust(storage, 'receive', ' PACK-1 ', 2), 'received');
  assert.equal(adjust(storage, 'receive', 'pack-1', 1), 'already_received');
  assert.equal(adjust(storage, 'cancel', 'CANCEL-1', 1), 'cancelled');
  assert.equal(adjust(storage, 'return', 'RETURN-1', 1), 'returned');
  assert.equal(adjust(storage, 'return', 'return-1', 1), 'already_adjusted');
  assert.equal(adjust(storage, 'return', 'TOO-MANY', 2), 'exceeds_returnable');

  const result = readInventoryState(storage);
  assert.deepEqual(result.movements.map(({ kind, reference, previousQuantity, newQuantity }) => [
    kind, reference, previousQuantity, newQuantity,
  ]), [
    ['return', 'RETURN-1', 6, 5],
    ['receive', 'PACK-1', 4, 6],
    ['manual', result.movements[2].reference, 0, 4],
  ]);
  assert.ok(result.movements.slice(0, 2).every(({ store, orderReference, query }) =>
    store === 'Robotistan' && orderReference === 'ADJUST' && query === 'X'));
  const [line] = result.deliveries[0].lines;
  assert.equal(result.movements[1].recordedAt, line.receipts[0].receivedAt);
  assert.equal(result.movements[0].recordedAt, line.adjustments[1].recordedAt);
});

test('existing stock loads without fabricated movements and failed writes preserve persisted history', () => {
  const storage = new MemoryStorage();
  storage.setItem(INVENTORY_KEY, JSON.stringify({
    entries: [{ query: 'X', quantity: 2 }],
    deliveries: [{ store: 'Robotistan', reference: 'ADJUST', receivedAt: 123, lines: [{ query: 'X', title: 'X', quantity: 3 }] }],
  }));
  assert.deepEqual(readInventoryState(storage).movements, []);
  saveInventoryEntry(storage, { query: 'X', quantity: 1 });
  const before = storage.getItem(INVENTORY_KEY);
  storage.failed = true;
  assert.throws(() => adjust(storage, 'return', 'RETURN-FAIL', 1), /storage quota/);
  assert.throws(() => removeInventoryEntry(storage, 'X'), /storage quota/);
  assert.equal(storage.getItem(INVENTORY_KEY), before);

  storage.failed = false;
  assert.equal(adjust(storage, 'return', 'RETURN-FAIL', 1), 'returned');
  const state = readInventoryState(storage);
  assert.deepEqual(state.entries, []);
  assert.equal(state.movements[0].newQuantity, 0);
  assert.equal(state.movements[0].previousQuantity, 1);
});
