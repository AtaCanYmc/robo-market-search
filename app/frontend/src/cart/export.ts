import type { Language } from '../i18n';
import type { CartLine, CartStoreGroup, OptimizationResponse } from '../types';

type ExportLine = CartLine & { originalQuery?: string; bomIndex?: number };

const labels = {
  tr: {
    headers: [
      'Satır Türü', 'Mağaza', 'BOM Satırı', 'Orijinal Parça', 'Seçilen Alternatif (MPN)',
      'Ürün Adı', 'Adet', 'Ürün Bağlantısı', 'Birim Fiyat (TL)', 'Ara Toplam (TL)',
      'Kargo (TL)', 'Kargo Dahil Toplam (TL)',
    ],
    item: 'Ürün',
    storeTotal: 'Mağaza Toplamı',
    grandTotal: 'Genel Toplam',
  },
  en: {
    headers: [
      'Row Type', 'Store', 'BOM Line', 'Original Part', 'Selected Alternative (MPN)',
      'Product Name', 'Quantity', 'Product URL', 'Unit Price (TRY)', 'Subtotal (TRY)',
      'Shipping (TRY)', 'Total Including Shipping (TRY)',
    ],
    item: 'Product',
    storeTotal: 'Store Total',
    grandTotal: 'Grand Total',
  },
};

export function recommendedGroups(result: OptimizationResponse): CartStoreGroup[] {
  if (result.recommended === 'split') return result.details.best_split?.groups ?? [];
  const store = result.details.cheapest_store;
  if (result.recommended !== 'single_store' || !store) return [];
  return [{
    store: store.store,
    items: store.items,
    subtotal: store.total_price,
    shipping: store.shipping_cost,
    total: store.total_with_shipping,
  }];
}

function csvCell(value: string | number): string {
  if (typeof value === 'number') return String(value);
  const safe = /^(?:[\t\r\n]|[\s\uFEFF]*[=+@-])/.test(value) ? "'" + value : value;
  return '"' + safe.replace(/"/g, '""') + '"';
}

export function buildCartCsv(
  result: OptimizationResponse,
  lines: readonly ExportLine[],
  language: Language,
): string | null {
  if (!result.success || result.total_cost === null) return null;

  const groups = recommendedGroups(result);
  if (groups.length === 0) return null;

  const text = labels[language];
  const rows: (string | number)[][] = [text.headers];
  for (const group of groups) {
    for (const item of group.items) {
      const line = lines[item.line_index];
      if (!line || !item.product) return null;

      rows.push([
        text.item, group.store, (line.bomIndex ?? item.line_index) + 1, line.originalQuery ?? item.query,
        line.exact_mpn ? item.query : '', item.product.name, item.quantity, item.product.url,
        item.product.price.toFixed(2), item.price.toFixed(2), '', '',
      ]);
    }
    rows.push([
      text.storeTotal, group.store, '', '', '', '', '', '', '',
      group.subtotal.toFixed(2), group.shipping.toFixed(2), group.total.toFixed(2),
    ]);
  }
  rows.push([text.grandTotal, '', '', '', '', '', '', '', '', '', '', result.total_cost.toFixed(2)]);

  return '\uFEFF' + rows.map((row) => row.map(csvCell).join(',')).join('\r\n') + '\r\n';
}
