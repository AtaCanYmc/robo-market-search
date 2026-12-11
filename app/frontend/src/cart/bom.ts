import type { CartLine } from '../types';

export const CART_MAX_LINES = 50;
export const CART_MAX_QUERY_LENGTH = 200;
export const CART_MAX_QUANTITY = 1_000_000;
export const BOM_MAX_BYTES = 1024 * 1024;

export interface BomTable {
  headers: string[];
  rows: { line: number; cells: string[] }[];
}

export interface BomMapping {
  query: number | null;
  quantity: number | null;
}

export type BomFileError = 'empty' | 'format' | 'read' | 'size' | 'tooMany';
export type BomRowError = 'name' | 'quantity';

export class BomError extends Error {
  readonly reason: BomFileError;
  readonly line?: number;

  constructor(reason: BomFileError, line?: number) {
    super(reason);
    this.reason = reason;
    this.line = line;
  }
}

function readRecords(text: string, delimiter: string, headerOnly = false): BomTable['rows'] {
  const rows: BomTable['rows'] = [];
  let cells: string[] = [];
  let value = '';
  let quoted = false;
  let closed = false;
  let line = 1;
  let start = 1;

  const endField = () => {
    cells.push(value);
    value = '';
    closed = false;
  };

  for (let index = 0; index <= text.length; index++) {
    const char = text[index];
    if (quoted) {
      if (char === undefined) throw new BomError('format', start);
      if (char === '"' && text[index + 1] === '"') {
        value += '"';
        index++;
      } else if (char === '"') {
        quoted = false;
        closed = true;
      } else {
        value += char;
        if (char === '\n' || (char === '\r' && text[index + 1] !== '\n')) line++;
      }
    } else if (char === '\n' || char === '\r' || char === undefined) {
      endField();
      if (cells.length > 1 || cells[0].trim()) {
        rows.push({ line: start, cells });
        if (headerOnly) return rows;
        if (rows.length > CART_MAX_LINES + 1) throw new BomError('tooMany');
      }
      cells = [];
      if (char === '\r' && text[index + 1] === '\n') index++;
      start = ++line;
    } else if (char === delimiter) {
      endField();
    } else if (char === '"' && !value && !closed) {
      quoted = true;
    } else if (closed || char === '"') {
      throw new BomError('format', start);
    } else {
      value += char;
    }
  }
  return rows;
}

export function parseDelimitedBom(text: string): BomTable {
  const content = text.replace(/^\uFEFF/, '');
  let delimiter = ',';
  let width = 0;
  for (const candidate of [',', ';', '\t']) {
    let count = 0;
    try {
      count = readRecords(content, candidate, true)[0]?.cells.length ?? 0;
    } catch (error) {
      if (!(error instanceof BomError)) throw error;
    }
    if (count > width) {
      width = count;
      delimiter = candidate;
    }
  }
  const [header, ...rows] = readRecords(content, delimiter);
  if (!header || !rows.length) throw new BomError('empty');
  const ragged = rows.find((row) => row.cells.length !== header.cells.length);
  if (ragged) throw new BomError('format', ragged.line);
  if (!header.cells.some((cell) => cell.trim())) throw new BomError('format', header.line);
  return { headers: header.cells.map((cell) => cell.trim()), rows };
}

export function parseKiCadXml(text: string): BomTable {
  if (/<!DOCTYPE/i.test(text)) throw new BomError('format');
  const doc = new DOMParser().parseFromString(text, 'application/xml');
  const components = Array.from(doc.querySelectorAll('export > components > comp'));
  if (doc.documentElement.tagName !== 'export' || doc.querySelector('parsererror') || !doc.querySelector('export > components')) {
    throw new BomError('format');
  }
  if (!components.length) throw new BomError('empty');
  if (components.length > CART_MAX_LINES) throw new BomError('tooMany');

  const customFields = new Set<string>();
  const entries = components.map((component) => {
    const fields = new Map<string, string>();
    for (const field of component.querySelectorAll(':scope > fields > field')) {
      const name = field.getAttribute('name')?.trim();
      if (!name) continue;
      customFields.add(name);
      fields.set(name, field.textContent ?? '');
    }
    return { component, fields };
  });
  const fieldNames = [...customFields];
  return {
    headers: ['Value', 'Qty', 'Reference', 'Footprint', ...fieldNames],
    rows: entries.map(({ component, fields }, index) => ({
      line: index + 1,
      cells: [
        component.querySelector(':scope > value')?.textContent ?? '',
        '1',
        component.getAttribute('ref') ?? '',
        component.querySelector(':scope > footprint')?.textContent ?? '',
        ...fieldNames.map((name) => fields.get(name) ?? ''),
      ],
    })),
  };
}

export function suggestBomMapping(headers: string[]): BomMapping {
  const normalized = headers.map((header) =>
    header.toLocaleLowerCase('tr').normalize('NFD').replace(/\p{Mark}/gu, '').replace(/ı/g, 'i').replace(/[\s_-]+/g, ''),
  );
  const find = (aliases: string[]) => {
    for (const name of aliases) {
      const index = normalized.indexOf(name);
      if (index !== -1 && index === normalized.lastIndexOf(name)) return index;
    }
    return null;
  };
  return {
    query: find(['partname', 'parcaadi', 'urunadi', 'bilesen', 'component', 'name', 'mpn', 'value', 'deger', 'part']),
    quantity: find(['quantity', 'qty', 'adet', 'miktar', 'count', '${quantity}']),
  };
}

export function mapBomRows(table: BomTable, mapping: BomMapping) {
  const items: CartLine[] = [];
  const errors: { line: number; reason: BomRowError }[] = [];
  const { query, quantity } = mapping;
  if (query === null || query === quantity) return { items, errors };
  for (const { line, cells } of table.rows) {
    const name = cells[query].trim();
    const rawQuantity = quantity === null ? '1' : cells[quantity].trim();
    const count = Number(rawQuantity);
    if (!name || Array.from(name).length > CART_MAX_QUERY_LENGTH) {
      errors.push({ line, reason: 'name' });
    } else if (!/^\d+$/.test(rawQuantity) || count < 1 || count > CART_MAX_QUANTITY) {
      errors.push({ line, reason: 'quantity' });
    } else {
      items.push({ query: name, quantity: count });
    }
  }
  return { items, errors };
}
