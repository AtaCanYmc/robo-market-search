import assert from 'node:assert/strict';
import { test } from 'node:test';
import { cartRequestItems, compareBomVersions, importBomRows, readBomProjects, saveBomVersion, validBomRows } from '../src/cart/projects.ts';

class MemoryStorage {
  data = new Map();
  fail = false;
  get length() { return this.data.size; }
  key(index) { return [...this.data.keys()][index] ?? null; }
  getItem(key) { return this.data.get(key) ?? null; }
  setItem(key, value) {
    if (this.fail) throw new Error('quota reached');
    this.data.set(key, value);
  }
}

const project = { id: 'controller', name: ' Motor kartı ' };
const bom = [
  { id: 'u1', query: 'SN74HC595D', quantity: 2 },
  { id: 'u2', query: 'SN74HC595D', quantity: 3 },
];
const alternative = { ...bom[0], query: 'CD74HC595M', exact_mpn: true, originalQuery: bom[0].query };

test('roundtrips multiple BOM snapshots without changing older versions', () => {
  const store = new MemoryStorage();
  const first = saveBomVersion(store, project, bom);
  const editable = readBomProjects(store).projects[0].versions[0].rows;
  editable[0] = alternative;
  const second = saveBomVersion(store, project, editable);
  const [reopened] = readBomProjects(store).projects;
  assert.equal(reopened.name, 'Motor kartı');
  assert.deepEqual(reopened.versions.map(({ id }) => id), [first, second]);
  assert.deepEqual(reopened.versions[0].rows, bom);
  assert.deepEqual(reopened.versions[1].rows, [alternative, bom[1]]);
  assert.deepEqual(cartRequestItems(reopened.versions[1].rows), [
    { query: 'CD74HC595M', quantity: 2, exact_mpn: true },
    { query: 'SN74HC595D', quantity: 3, exact_mpn: undefined },
  ]);
});

test('separate projects and revisions append without overwriting each other', () => {
  const store = new MemoryStorage();
  const older = saveBomVersion(store, project, bom);
  const other = saveBomVersion(store, { id: 'power-board', name: 'Güç kartı' }, [bom[0]]);
  const newer = saveBomVersion(store, project, [alternative, bom[1]]);
  const archived = saveBomVersion(store, project, bom);
  const { projects } = readBomProjects(store);
  assert.equal(projects.length, 2);
  assert.deepEqual(projects.find(({ id }) => id === project.id).versions.map(({ id }) => id), [older, newer, archived]);
  assert.deepEqual(projects.find(({ id }) => id === 'power-board').versions.map(({ id }) => id), [other]);
});

test('compares duplicate line quantities and keeps additions, removals and substitutions distinct', () => {
  const removed = { id: 'old', query: 'Old part', quantity: 1 };
  const added = { id: 'new', query: 'Relay', quantity: 2 };
  const revised = [{ ...alternative, quantity: 4 }, bom[1], added];
  const diff = compareBomVersions([...bom, removed], revised);
  assert.deepEqual(diff.map(({ kind }) => kind), ['changed', 'added', 'removed']);
  assert.deepEqual(diff[0].before, { row: bom[0], index: 0 });
  assert.deepEqual(diff[0].after, { row: revised[0], index: 0 });
  assert.deepEqual(compareBomVersions(revised, revised), []);
});

test('reports reordered rows without treating a simple insertion as a reorder', () => {
  assert.deepEqual(compareBomVersions(bom, [bom[1], bom[0]]).map(({ kind }) => kind), ['moved', 'moved']);
  assert.deepEqual(compareBomVersions(bom, [{ id: 'new', query: 'Relay', quantity: 1 }, ...bom])
    .map(({ kind }) => kind), ['added']);
});

test('reimporting a revised BOM retains the identity of matching repeated lines', () => {
  const imported = importBomRows([alternative, bom[1]], [
    { query: 'SN74HC595D', quantity: 4 },
    { query: 'SN74HC595D', quantity: 3 },
    { query: 'SN74HC595D', quantity: 1 },
  ]);
  assert.deepEqual(imported.slice(0, 2).map(({ id }) => id), ['u1', 'u2']);
  assert.ok(!['u1', 'u2'].includes(imported[2].id));
  assert.deepEqual(compareBomVersions(bom, imported).map(({ kind }) => kind), ['changed', 'added']);
});

test('invalid BOMs and failed writes leave previous versions intact', () => {
  const store = new MemoryStorage();
  const existing = saveBomVersion(store, project, bom);
  assert.equal(validBomRows([{ ...bom[0], quantity: NaN }]), false);
  assert.equal(validBomRows([bom[0], bom[0]]), false);
  assert.throws(() => saveBomVersion(store, project, [{ ...bom[0], quantity: 0 }]));
  store.fail = true;
  assert.throws(() => saveBomVersion(store, project, bom), /quota reached/);
  assert.deepEqual(readBomProjects(store).projects[0].versions.map(({ id }) => id), [existing]);
});

test('unreadable snapshots do not prevent opening other versions', () => {
  const store = new MemoryStorage();
  const version = saveBomVersion(store, project, bom);
  store.setItem('ROBO_BOM_VERSION_V1:unreadable', '{');
  store.setItem('unrelated', '{');
  const data = readBomProjects(store);
  assert.equal(data.unreadable, 1);
  assert.deepEqual(data.projects[0].versions.map(({ id }) => id), [version]);
});
