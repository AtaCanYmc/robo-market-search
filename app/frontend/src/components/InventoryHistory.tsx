import { useState } from 'react';
import { Download } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { partKey } from '../cart/inventory';
import { downloadCsv } from '../cart/csv';
import { buildInventoryHistoryCsv, filterInventoryHistory } from '../cart/inventory-history';
import type { InventoryMovement } from '../cart/inventory';

const pageSize = 25;

export function InventoryHistory({ movements }: { movements: InventoryMovement[] }) {
  const { t, lang } = useTheme();
  const [selected, setSelected] = useState('');
  const [from, setFrom] = useState('');
  const [to, setTo] = useState('');
  const [limit, setLimit] = useState(pageSize);
  const parts = new Map<string, string>();
  for (const { query } of movements) {
    const key = partKey(query);
    if (!parts.has(key)) parts.set(key, query);
  }
  const activePart = parts.has(selected) ? selected : '';
  const filtered = filterInventoryHistory(movements, activePart, from, to);
  const labels = {
    manual: t('inventoryHistoryManual'),
    receive: t('inventoryHistoryReceived'),
    return: t('inventoryHistoryReturned'),
  };

  return (
    <details className="rounded border border-slate-200 p-2 dark:border-slate-700">
      <summary className="cursor-pointer font-semibold">{t('inventoryHistory')}</summary>
      {movements.length === 0 ? <p className="pt-2">{t('inventoryHistoryEmpty')}</p> : (
        <div className="space-y-2 pt-2">
          <label className="grid gap-1">
            {t('inventoryHistoryPart')}
            <select className="min-w-0 rounded border border-slate-300 bg-white p-1.5 dark:border-slate-700 dark:bg-[#0B0F17]"
              value={activePart} onChange={(event) => { setSelected(event.target.value); setLimit(pageSize); }}>
              <option value="">{t('inventoryHistoryAll')}</option>
              {[...parts].sort(([, a], [, b]) => a.localeCompare(b, lang)).map(([key, name]) => (
                <option key={key} value={key}>{name}</option>
              ))}
            </select>
          </label>
          <div className="grid gap-2 sm:grid-cols-2">
            <label className="grid min-w-0 gap-1">
              {t('inventoryHistoryFrom')}
              <input type="date" value={from} className="min-w-0 rounded border border-slate-300 bg-transparent p-1.5 dark:border-slate-700"
                onInput={(event) => { setFrom(event.currentTarget.value); setLimit(pageSize); }} />
            </label>
            <label className="grid min-w-0 gap-1">
              {t('inventoryHistoryTo')}
              <input type="date" value={to} className="min-w-0 rounded border border-slate-300 bg-transparent p-1.5 dark:border-slate-700"
                onInput={(event) => { setTo(event.currentTarget.value); setLimit(pageSize); }} />
            </label>
          </div>
          <button type="button" disabled={!filtered?.length}
            className="inline-flex items-center gap-1.5 rounded border border-slate-300 px-2.5 py-1.5 disabled:opacity-50 dark:border-slate-700"
            onClick={() => {
              if (!filtered?.length) return;
              const headers = [
                `${t('watchDate')} (UTC)`, t('inventoryHistoryPart'), t('deliveryAction'), t('inventoryHistoryReference'),
                t('thSupplier'), t('deliveryReference'), t('inventoryHistoryBefore'), t('inventoryHistoryAfter'),
              ];
              downloadCsv(buildInventoryHistoryCsv(filtered, headers, labels),
                lang === 'tr' ? 'robo-market-envanter-hareketleri.csv' : 'robo-market-inventory-movements.csv');
            }}>
            <Download className="h-4 w-4" aria-hidden="true" />{t('inventoryHistoryDownload')}
          </button>
          {filtered === null && <p role="alert">{t('inventoryHistoryBadRange')}</p>}
          {filtered?.length === 0 && <p role="status">{t('inventoryHistoryNoMatches')}</p>}
          {!!filtered?.length && <div className="max-h-80 overflow-auto" tabIndex={0} role="region" aria-label={t('inventoryHistory')}>
            <table className="w-full text-left">
              <caption className="sr-only">{t('inventoryHistory')}</caption>
              <thead>
                <tr className="align-bottom">
                  {(['watchDate', 'inventoryHistoryPart', 'deliveryAction', 'inventoryHistoryReference', 'inventoryHistoryBefore', 'inventoryHistoryAfter'] as const)
                    .map((label) => <th key={label} scope="col" className="p-1">{t(label)}</th>)}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-700">
                {filtered.slice(0, limit).map((movement) => (
                  <tr key={movement.id} className="align-top">
                    <td className="p-1">{new Date(movement.recordedAt).toLocaleString(lang)}</td>
                    <td className="min-w-20 break-words p-1">{movement.query}</td>
                    <td className="p-1">{labels[movement.kind]}</td>
                    <td className="min-w-24 break-all p-1">
                      {movement.reference}
                      {movement.kind !== 'manual' && <span className="block">{movement.store} · {movement.orderReference}</span>}
                    </td>
                    <td className="p-1">{movement.previousQuantity}</td>
                    <td className="p-1">{movement.newQuantity}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>}
          {filtered && filtered.length > limit && (
            <button type="button" className="rounded border border-slate-300 px-2.5 py-1.5 dark:border-slate-700"
              onClick={() => setLimit(limit + pageSize)}>{t('inventoryHistoryMore')}</button>
          )}
        </div>
      )}
    </details>
  );
}
