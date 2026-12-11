import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BomError, mapBomRows, parseDelimitedBom, suggestBomMapping } from '../src/cart/bom.ts';

test('parses KiCad headers, escaped quotes, multiline values, and repeated rows', () => {
  const table = parseDelimitedBom(
    '\uFEFF"Reference","Qty","Value","Footprint"\r\n' +
    '"U1,U2","2","ESP32 ""WROOM""","Module:ESP32"\r\n' +
    '"U3","1","ESP32 ""WROOM""","Module:ESP32"\r\n' +
    '"J1","1","Connector\r\n2-pin",""',
  );
  const mapping = suggestBomMapping(table.headers);
  assert.deepEqual(mapping, { query: 2, quantity: 1 });
  assert.deepEqual(mapBomRows(table, mapping), {
    items: [
      { query: 'ESP32 "WROOM"', quantity: 2 },
      { query: 'ESP32 "WROOM"', quantity: 1 },
      { query: 'Connector\r\n2-pin', quantity: 1 },
    ],
    errors: [],
  });
});

test('maps Turkish semicolon CSV and custom TSV columns', () => {
  const csv = parseDelimitedBom('Parça Adı;MİKTAR;Not\r\n"Röle, 5V";3;"A;B"\r\n');
  assert.deepEqual(mapBomRows(csv, suggestBomMapping(csv.headers)).items, [{ query: 'Röle, 5V', quantity: 3 }]);
  const tsv = parseDelimitedBom('X\tY\tZ\nnotes\t2\tSTM32\nnotes\t4\tSTM32');
  assert.deepEqual(suggestBomMapping(tsv.headers), { query: null, quantity: null });
  assert.deepEqual(mapBomRows(tsv, { query: 2, quantity: 1 }).items, [
    { query: 'STM32', quantity: 2 },
    { query: 'STM32', quantity: 4 },
  ]);
});

test('defaults to one per line when quantity is unmapped and never guesses duplicate headers', () => {
  const table = parseDelimitedBom('Name,Name\nESP32,ESP\nESP32,ESP');
  assert.deepEqual(suggestBomMapping(table.headers), { query: null, quantity: null });
  assert.deepEqual(mapBomRows(table, { query: 0, quantity: null }).items.map((item) => item.quantity), [1, 1]);
  assert.deepEqual(mapBomRows(table, { query: 0, quantity: 0 }).items, []);
});

test('reports source lines for invalid quantity and names after blank and multiline records', () => {
  const table = parseDelimitedBom('Name,Qty\n\n"A\nB",1\n,3\nESP,0\nESP,1.5\nESP,-5\nESP,1e3\nESP,\nESP,1000001');
  const preview = mapBomRows(table, suggestBomMapping(table.headers));
  assert.deepEqual(preview.items, [{ query: 'A\nB', quantity: 1 }]);
  assert.deepEqual(preview.errors, [
    { line: 5, reason: 'name' },
    ...[6, 7, 8, 9, 10, 11].map((line) => ({ line, reason: 'quantity' })),
  ]);
});

test('reports malformed CSV and requires at least one data row', () => {
  for (const content of ['Name,Qty\n"ESP,2', 'Name,Qty\nESP,2,unexpected', 'Name,Qty\n"ESP"x,2']) {
    assert.throws(() => parseDelimitedBom(content), { name: 'Error', reason: 'format', line: 2 });
  }
  for (const content of ['', 'Name,Qty\n\n']) {
    assert.throws(() => parseDelimitedBom(content), (error) => error instanceof BomError && error.reason === 'empty');
  }
});

test('allows the full cart limit and rejects overflow without truncation', () => {
  const content = 'Name,Qty\n' + 'ESP32,1\n'.repeat(50);
  assert.equal(parseDelimitedBom(content).rows.length, 50);
  assert.throws(() => parseDelimitedBom(content + 'ESP32,1'), { reason: 'tooMany' });
});
