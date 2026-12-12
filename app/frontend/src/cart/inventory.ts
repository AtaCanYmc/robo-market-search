import { CART_MAX_QUANTITY, CART_MAX_QUERY_LENGTH } from './bom.ts';
import { newBomId } from './projects.ts';
import type { CartRow } from './projects';

export interface InventoryEntry {
  query: string;
  quantity: number;
}

export const INVENTORY_KEY = 'ROBO_COMPONENT_INVENTORY_V1';
export const ORDER_REFERENCE_LIMIT = 100;

export interface LineReceipt {
  reference: string;
  quantity: number;
  receivedAt: number;
}

export type DeliveryAction = 'receive' | 'cancel' | 'return';

export interface DeliveryOperation {
  kind: DeliveryAction;
  reference: string;
  quantity: number;
}

interface LineAdjustment extends DeliveryOperation {
  kind: 'cancel' | 'return';
  recordedAt: number;
}

export interface DeliveryLine extends InventoryEntry {
  title: string;
  receipts?: LineReceipt[];
  adjustments?: LineAdjustment[];
}

export interface Delivery {
  store: string;
  reference: string;
  lines: DeliveryLine[];
  receivedAt: number | null;
}

interface StockChange {
  query: string;
  previousQuantity: number;
  newQuantity: number;
}

type MovementSource =
  | { kind: 'manual' }
  | { kind: 'receive' | 'return'; reference: string; store: string; orderReference: string };

export type InventoryMovement = StockChange & MovementSource & {
  id: string;
  reference: string;
  recordedAt: number;
};

export interface InventoryState {
  entries: InventoryEntry[];
  deliveries: Delivery[];
  movements: InventoryMovement[];
}

export type DeliveryOutcome = 'registered' | 'already_registered' | 'received' | 'already_received'
  | 'cancelled' | 'returned' | 'already_adjusted' | 'exceeds_remaining' | 'exceeds_returnable' | 'insufficient_inventory';

export function withInventoryWrite<T>(action: () => T, requireLock = false): Promise<T> {
  const locks = globalThis.navigator?.locks;
  if (locks) return locks.request(INVENTORY_KEY, action);
  if (requireLock) return Promise.reject(new Error('Delivery storage requires Web Locks'));
  return Promise.resolve().then(action);
}


export function partKey(query: string): string {
  return query.normalize('NFC').trim().replace(/\s+/g, ' ').toLowerCase().replace(/i\u0307/g, 'i');
}

export function validInventoryEntry(entry: InventoryEntry): boolean {
  return Boolean(entry && typeof entry.query === 'string' && entry.query.trim()
    && Array.from(entry.query.trim()).length <= CART_MAX_QUERY_LENGTH)
    && Number.isInteger(entry.quantity) && entry.quantity > 0 && entry.quantity <= CART_MAX_QUANTITY;
}

function validOrderReference(reference: unknown): reference is string {
  return typeof reference === 'string' && Boolean(reference.trim()) && reference.trim().length <= ORDER_REFERENCE_LIMIT;
}

function referenceKey(reference: string): string {
  return reference.trim().toLowerCase();
}

function deliveryKey(store: string, reference: string): string {
  return JSON.stringify([referenceKey(store), referenceKey(reference)]);
}

function receiptTotal(line: DeliveryLine): number {
  return line.receipts?.reduce((count, receipt) => count + receipt.quantity, 0) ?? 0;
}

export function deliveredQuantity(delivery: Delivery, line: DeliveryLine): number {
  return delivery.receivedAt === null ? receiptTotal(line) : line.quantity;
}

export function deliveryLineBalance(delivery: Delivery, line: DeliveryLine) {
  const received = deliveredQuantity(delivery, line);
  let cancelled = 0;
  let returned = 0;
  for (const adjustment of line.adjustments ?? []) {
    if (adjustment.kind === 'cancel') cancelled += adjustment.quantity;
    else returned += adjustment.quantity;
  }
  return { received, cancelled, returned, remaining: line.quantity - received - cancelled, returnable: received - returned };
}

function validDeliveryLine(line: DeliveryLine): boolean {
  if (!validInventoryEntry(line) || typeof line.title !== 'string') return false;
  const receipts = line.receipts ?? [];
  const adjustments = line.adjustments ?? [];
  return Array.isArray(receipts)
    && receipts.every((receipt) => receipt && validOrderReference(receipt.reference)
      && Number.isInteger(receipt.quantity) && receipt.quantity > 0 && Number.isFinite(receipt.receivedAt))
    && new Set(receipts.map(({ reference }) => referenceKey(reference))).size === receipts.length
    && receiptTotal(line) <= line.quantity
    && Array.isArray(adjustments)
    && adjustments.every((adjustment) => adjustment && ['cancel', 'return'].includes(adjustment.kind)
      && validOrderReference(adjustment.reference) && Number.isInteger(adjustment.quantity)
      && adjustment.quantity > 0 && Number.isFinite(adjustment.recordedAt))
    && new Set(adjustments.map(({ kind, reference }) => deliveryKey(kind, reference))).size === adjustments.length;
}

function validDelivery(delivery: Delivery): boolean {
  return Boolean(delivery && typeof delivery.store === 'string' && delivery.store.trim())
    && validOrderReference(delivery.reference)
    && Array.isArray(delivery.lines) && delivery.lines.length > 0
    && delivery.lines.every(validDeliveryLine)
    && (delivery.receivedAt === null || Number.isFinite(delivery.receivedAt))
    && delivery.lines.every((line) => {
      const balance = deliveryLineBalance(delivery, line);
      return balance.remaining >= 0 && balance.returnable >= 0;
    });
}

function validMovement(movement: InventoryMovement): boolean {
  return Boolean(movement && typeof movement.id === 'string' && movement.id
    && typeof movement.query === 'string' && movement.query.trim()
    && validOrderReference(movement.reference) && Number.isFinite(movement.recordedAt))
    && [movement.previousQuantity, movement.newQuantity].every((quantity) =>
      Number.isInteger(quantity) && quantity >= 0 && quantity <= CART_MAX_QUANTITY)
    && movement.previousQuantity !== movement.newQuantity
    && (movement.kind === 'manual'
      || ((movement.kind === 'receive' || movement.kind === 'return') && typeof movement.store === 'string'
        && Boolean(movement.store.trim()) && validOrderReference(movement.orderReference)));
}

function recordMovement(state: InventoryState, change: StockChange, source: MovementSource, recordedAt: number) {
  if (change.previousQuantity === change.newQuantity) return;
  const id = newBomId();
  state.movements.unshift({ ...source, ...change, id, recordedAt, reference: source.kind === 'manual' ? `M-${id}` : source.reference });
}

export function readInventoryState(storage: Storage): InventoryState {
  const data = JSON.parse(storage.getItem(INVENTORY_KEY) ?? '[]');
  if (!data) throw new Error('Invalid inventory data');
  const state: InventoryState = Array.isArray(data)
    ? { entries: data, deliveries: [], movements: [] }
    : { ...data, movements: data.movements ?? [] };
  if (!Array.isArray(state.entries) || !state.entries.every(validInventoryEntry)
    || new Set(state.entries.map(({ query }) => partKey(query))).size !== state.entries.length
    || !Array.isArray(state.deliveries) || !state.deliveries.every(validDelivery)
    || new Set(state.deliveries.map(({ store, reference }) => deliveryKey(store, reference))).size !== state.deliveries.length
    || !Array.isArray(state.movements) || !state.movements.every(validMovement)) {
    throw new Error('Invalid inventory data');
  }
  return state;
}

export function readInventory(storage: Storage): InventoryEntry[] {
  return readInventoryState(storage).entries;
}

function writeInventoryState(storage: Storage, state: InventoryState) {
  storage.setItem(INVENTORY_KEY, JSON.stringify(state));
}

export function saveInventoryEntry(storage: Storage, entry: InventoryEntry): InventoryEntry[] {
  if (!validInventoryEntry(entry)) throw new Error('Invalid inventory entry');
  const state = readInventoryState(storage);
  const index = state.entries.findIndex(({ query }) => partKey(query) === partKey(entry.query));
  const updated = { query: entry.query.trim(), quantity: entry.quantity };
  const previousQuantity = state.entries[index]?.quantity ?? 0;
  recordMovement(state, { query: updated.query, previousQuantity, newQuantity: updated.quantity }, { kind: 'manual' }, Date.now());
  if (index === -1) state.entries.push(updated);
  else state.entries[index] = updated;
  writeInventoryState(storage, state);
  return state.entries;
}

export function removeInventoryEntry(storage: Storage, name: string): InventoryEntry[] {
  const state = readInventoryState(storage);
  const index = state.entries.findIndex(({ query }) => partKey(query) === partKey(name));
  const previous = state.entries[index];
  if (!previous) return state.entries;
  state.entries.splice(index, 1);
  recordMovement(state, { query: previous.query, previousQuantity: previous.quantity, newQuantity: 0 }, { kind: 'manual' }, Date.now());
  writeInventoryState(storage, state);
  return state.entries;
}

export function registerDelivery(storage: Storage, store: string, reference: string, lines: DeliveryLine[]): DeliveryOutcome {
  const delivery = { store: store.trim(), reference: reference.trim(), lines, receivedAt: null };
  if (!validDelivery(delivery)) throw new Error('Invalid delivery');

  const state = readInventoryState(storage);
  const key = deliveryKey(store, reference);
  if (state.deliveries.some((saved) => deliveryKey(saved.store, saved.reference) === key)) return 'already_registered';

  state.deliveries.unshift({ ...delivery, lines: lines.map(({ query, quantity, title }) => ({ query, quantity, title })) });
  writeInventoryState(storage, state);
  return 'registered';
}

export function applyDeliveryLineOperation(
  storage: Storage,
  store: string,
  orderReference: string,
  lineIndex: number,
  operation: DeliveryOperation,
): DeliveryOutcome {
  const { kind, reference, quantity } = operation;
  if (!['receive', 'cancel', 'return'].includes(kind)
    || !validOrderReference(reference) || !Number.isInteger(quantity) || quantity < 1) {
    throw new Error('Invalid operation reference or quantity');
  }

  const state = readInventoryState(storage);
  const key = deliveryKey(store, orderReference);
  const delivery = state.deliveries.find((saved) => deliveryKey(saved.store, saved.reference) === key);
  const line = delivery?.lines[lineIndex];
  if (!delivery || !line) throw new Error('Unknown delivery line');
  if (kind === 'receive' && line.receipts?.some((receipt) => referenceKey(receipt.reference) === referenceKey(reference))) {
    return 'already_received';
  }
  if (line.adjustments?.some((entry) => entry.kind === kind && referenceKey(entry.reference) === referenceKey(reference))) {
    return 'already_adjusted';
  }

  const balance = deliveryLineBalance(delivery, line);
  if (kind !== 'return' && quantity > balance.remaining) return 'exceeds_remaining';
  if (kind === 'return' && quantity > balance.returnable) return 'exceeds_returnable';

  const recordedAt = Date.now();
  if (kind !== 'cancel') {
    const name = partKey(line.query);
    const index = state.entries.findIndex((entry) => partKey(entry.query) === name);
    const existing = state.entries[index];
    const nextQuantity = (existing?.quantity ?? 0) + (kind === 'receive' ? quantity : -quantity);
    if (nextQuantity < 0) return 'insufficient_inventory';
    if (nextQuantity > CART_MAX_QUANTITY) throw new Error('Inventory quantity limit exceeded');
    const updated = { query: existing?.query ?? line.query.trim(), quantity: nextQuantity };
    if (nextQuantity === 0) state.entries.splice(index, 1);
    else if (existing) state.entries[index] = updated;
    else state.entries.push(updated);

    recordMovement(state, { query: updated.query, previousQuantity: existing?.quantity ?? 0, newQuantity: nextQuantity },
      { kind, reference: reference.trim(), store: delivery.store, orderReference: delivery.reference }, recordedAt);
  }

  if (kind === 'receive') {
    line.receipts = [...(line.receipts ?? []), { reference: reference.trim(), quantity, receivedAt: recordedAt }];
    if (delivery.lines.every((item) => receiptTotal(item) === item.quantity)) delivery.receivedAt = recordedAt;
  } else {
    line.adjustments = [...(line.adjustments ?? []), { kind, reference: reference.trim(), quantity, recordedAt }];
  }
  writeInventoryState(storage, state);
  return kind === 'receive' ? 'received' : kind === 'cancel' ? 'cancelled' : 'returned';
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
