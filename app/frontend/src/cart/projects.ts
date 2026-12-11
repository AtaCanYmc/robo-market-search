import type { CartLine } from '../types';
import { CART_MAX_LINES, CART_MAX_QUANTITY, CART_MAX_QUERY_LENGTH } from './bom.ts';

export interface CartRow extends CartLine {
  id: string;
  originalQuery?: string;
}

export interface BomVersion {
  id: string;
  projectId: string;
  name: string;
  createdAt: number;
  rows: CartRow[];
}

export interface BomProject {
  id: string;
  name: string;
  versions: BomVersion[];
}

interface LocatedRow {
  row: CartRow;
  index: number;
}

export type BomDifference =
  | { kind: 'added'; after: LocatedRow }
  | { kind: 'removed'; before: LocatedRow }
  | { kind: 'changed' | 'moved'; before: LocatedRow; after: LocatedRow };

const prefix = 'ROBO_BOM_VERSION_V1:';
export const BOM_PROJECT_NAME_LIMIT = 80;

export function newBomId(): string {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) => byte.toString(16).padStart(2, '0')).join('');
}

function validQuery(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0 && Array.from(value).length <= CART_MAX_QUERY_LENGTH;
}

export function validBomRows(rows: readonly CartRow[]): boolean {
  return rows.length > 0 && rows.length <= CART_MAX_LINES
    && rows.every((row) => row && typeof row.id === 'string' && row.id.length > 0
      && validQuery(row.query) && Number.isInteger(row.quantity) && row.quantity > 0 && row.quantity <= CART_MAX_QUANTITY
      && (row.exact_mpn === undefined || typeof row.exact_mpn === 'boolean')
      && (row.originalQuery === undefined || validQuery(row.originalQuery)))
    && new Set(rows.map(({ id }) => id)).size === rows.length;
}

export function cartRequestItems(rows: readonly CartRow[]): CartLine[] {
  return rows.map(({ query, quantity, exact_mpn }) => ({ query, quantity, exact_mpn }));
}

export function importBomRows(previous: readonly CartRow[], lines: readonly CartLine[]): CartRow[] {
  const repeated = new Map<string, string[]>();
  for (const row of previous) {
    const query = row.originalQuery ?? row.query;
    const ids = repeated.get(query) ?? [];
    ids.push(row.id);
    repeated.set(query, ids);
  }
  return lines.map((line) => ({ ...line, id: repeated.get(line.query)?.shift() ?? newBomId() }));
}

export function compareBomVersions(before: readonly CartRow[], after: readonly CartRow[]): BomDifference[] {
  const locate = (rows: readonly CartRow[]) => new Map(rows.map((row, index) => [row.id, { row, index }]));
  const oldRows = locate(before);
  const newRows = locate(after);
  const relativeOrder = new Map(before.filter(({ id }) => newRows.has(id)).map(({ id }, index) => [id, index]));
  let commonIndex = 0;
  const differences: BomDifference[] = [];

  for (const next of newRows.values()) {
    const old = oldRows.get(next.row.id);
    if (!old) {
      differences.push({ kind: 'added', after: next });
      continue;
    }
    const moved = relativeOrder.get(next.row.id) !== commonIndex++;
    if (old.row.query !== next.row.query || old.row.quantity !== next.row.quantity
      || Boolean(old.row.exact_mpn) !== Boolean(next.row.exact_mpn) || old.row.originalQuery !== next.row.originalQuery) {
      differences.push({ kind: 'changed', before: old, after: next });
    } else if (moved) {
      differences.push({ kind: 'moved', before: old, after: next });
    }
  }
  for (const entry of oldRows.values()) {
    if (!newRows.has(entry.row.id)) differences.push({ kind: 'removed', before: entry });
  }
  return differences;
}

export function readBomProjects(storage: Storage): { projects: BomProject[]; unreadable: number } {
  const projects = new Map<string, BomProject>();
  let unreadable = 0;
  for (let index = 0; index < storage.length; index++) {
    const key = storage.key(index);
    if (!key?.startsWith(prefix)) continue;
    try {
      const version: BomVersion = JSON.parse(storage.getItem(key) ?? '');
      if (version.id !== key.slice(prefix.length) || typeof version.projectId !== 'string' || !version.projectId
        || typeof version.name !== 'string' || !version.name.trim() || version.name.length > BOM_PROJECT_NAME_LIMIT
        || !Number.isFinite(version.createdAt) || !Array.isArray(version.rows) || !validBomRows(version.rows)) {
        unreadable++;
        continue;
      }
      const project = projects.get(version.projectId) ?? { id: version.projectId, name: version.name, versions: [] };
      project.versions.push(version);
      projects.set(project.id, project);
    } catch {
      unreadable++;
    }
  }

  const sorted = [...projects.values()];
  for (const project of sorted) {
    project.versions.sort((a, b) => a.createdAt - b.createdAt || a.id.localeCompare(b.id));
  }
  sorted.sort((a, b) => b.versions[b.versions.length - 1].createdAt - a.versions[a.versions.length - 1].createdAt);
  return { projects: sorted, unreadable };
}

export function saveBomVersion(storage: Storage, project: Pick<BomProject, 'id' | 'name'>, rows: readonly CartRow[]): string {
  const name = project.name.trim();
  if (!project.id || !name || name.length > BOM_PROJECT_NAME_LIMIT || !validBomRows(rows)) {
    throw new Error('Invalid BOM project or rows');
  }
  const id = newBomId();
  const history = readBomProjects(storage).projects.find(({ id: projectId }) => projectId === project.id)?.versions ?? [];
  const latest = history[history.length - 1];
  const createdAt = latest ? Math.max(Date.now(), latest.createdAt + 1) : Date.now();
  const version = { id, projectId: project.id, name, createdAt, rows };
  storage.setItem(prefix + id, JSON.stringify(version));
  return id;
}
