import { CART_MAX_QUANTITY, CART_MAX_QUERY_LENGTH } from './bom.ts';
import type { CartRow } from './projects';

export interface InventoryEntry {
  query: string;
  quantity: number;
}

export const INVENTORY_KEY = 'ROBO_COMPONENT_INVENTORY_V1';

function partKey(query: string): string {
  return query.normalize('NFC').trim().replace(/\s+/g, ' ').toLowerCase().replace(/i\u0307/g, 'i');
}

export function validInventoryEntry(entry: InventoryEntry): boolean {
  return Boolean(entry && typeof entry.query === 'string' && entry.query.trim()
    && Array.from(entry.query.trim()).length <= CART_MAX_QUERY_LENGTH)
    && Number.isInteger(entry.quantity) && entry.quantity > 0 && entry.quantity <= CART_MAX_QUANTITY;
}

export function readInventory(storage: Storage): InventoryEntry[] {
  const entries: unknown = JSON.parse(storage.getItem(INVENTORY_KEY) ?? '[]');
  if (!Array.isArray(entries) || !entries.every(validInventoryEntry)
    || new Set(entries.map(({ query }) => partKey(query))).size !== entries.length) {
    throw new Error('Invalid inventory data');
  }
  return entries;
}

export function saveInventoryEntry(storage: Storage, entry: InventoryEntry): InventoryEntry[] {
  if (!validInventoryEntry(entry)) throw new Error('Invalid inventory entry');
  const entries = readInventory(storage);
  const index = entries.findIndex(({ query }) => partKey(query) === partKey(entry.query));
  const updated = { query: entry.query.trim(), quantity: entry.quantity };
  if (index === -1) entries.push(updated);
  else entries[index] = updated;
  storage.setItem(INVENTORY_KEY, JSON.stringify(entries));
  return entries;
}

export function removeInventoryEntry(storage: Storage, name: string): InventoryEntry[] {
  const entries = readInventory(storage).filter(({ query }) => partKey(query) !== partKey(name));
  storage.setItem(INVENTORY_KEY, JSON.stringify(entries));
  return entries;
}

export function allocateInventory(rows: readonly CartRow[], entries: readonly InventoryEntry[]) {
  const available = new Map(entries.map(({ query, quantity }) => [partKey(query), quantity]));
  const covered: number[] = [];
  const purchases: (CartRow & { bomIndex: number })[] = [];

  for (const [bomIndex, row] of rows.entries()) {
    if (!Number.isInteger(row.quantity) || row.quantity < 1) {
      covered.push(0);
      continue;
    }
    const key = partKey(row.query);
    const onHand = available.get(key) ?? 0;
    const used = Math.min(row.quantity, onHand);
    covered.push(used);
    available.set(key, onHand - used);
    const missing = row.quantity - used;
    if (missing > 0) purchases.push({ ...row, quantity: missing, bomIndex });
  }

  return { covered, purchases };
}
