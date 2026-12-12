import { serializeCsv } from './csv.ts';
import { partKey } from './inventory.ts';
import type { InventoryMovement } from './inventory';

function localMidnight(value: string): Date {
  const date = new Date(value + 'T00:00:00');
  const [year, month, day] = value.split('-').map(Number);
  if (!/^\d{4,}-\d{2}-\d{2}$/.test(value)
    || date.getFullYear() !== year || date.getMonth() + 1 !== month || date.getDate() !== day) {
    return new Date(NaN);
  }
  return date;
}

export function filterInventoryHistory(
  movements: readonly InventoryMovement[],
  part: string,
  from: string,
  to: string,
): InventoryMovement[] | null {
  const start = from ? localMidnight(from).getTime() : -Infinity;
  const endDay = to ? localMidnight(to) : undefined;
  if (Number.isNaN(start) || (endDay && (Number.isNaN(endDay.getTime()) || start > endDay.getTime()))) return null;
  if (endDay) endDay.setDate(endDay.getDate() + 1);
  const end = endDay?.setHours(0, 0, 0, 0) ?? Infinity;
  const key = partKey(part);
  return movements.filter(({ query, recordedAt }) =>
    (!key || partKey(query) === key) && recordedAt >= start && recordedAt < end);
}

export function buildInventoryHistoryCsv(
  movements: readonly InventoryMovement[],
  headers: readonly string[],
  labels: Record<InventoryMovement['kind'], string>,
): string {
  return serializeCsv([
    headers,
    ...movements.map((movement) => [
      new Date(movement.recordedAt).toISOString(), movement.query, labels[movement.kind], movement.reference,
      movement.kind === 'manual' ? '' : movement.store,
      movement.kind === 'manual' ? '' : movement.orderReference,
      movement.previousQuantity, movement.newQuantity,
    ]),
  ]);
}
