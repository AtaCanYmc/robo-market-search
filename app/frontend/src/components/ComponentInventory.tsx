import { useState } from 'react';
import { useTheme } from '../context/ThemeContext';
import { CART_MAX_QUANTITY, CART_MAX_QUERY_LENGTH } from '../cart/bom';
import { validInventoryEntry } from '../cart/inventory';
import type { InventoryEntry, InventoryMovement } from '../cart/inventory';
import { InventoryHistory } from './InventoryHistory';

const input = 'min-w-0 rounded border border-slate-300 bg-white p-1.5 dark:border-slate-700 dark:bg-[#0B0F17]';
const button = 'rounded border border-slate-300 px-2.5 py-1.5 font-semibold disabled:opacity-50 dark:border-slate-700';

export function ComponentInventory({ entries, movements, error, onSave, onRemove }: {
  entries: InventoryEntry[];
  movements: InventoryMovement[];
  error: boolean;
  onSave: (entry: InventoryEntry) => Promise<boolean>;
  onRemove: (query: string) => Promise<boolean>;
}) {
  const { t } = useTheme();
  const [query, setQuery] = useState('');
  const [quantity, setQuantity] = useState(1);
  const [editing, setEditing] = useState(false);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const draft = { query, quantity };

  const reset = () => {
    setEditing(false);
    setQuery('');
    setQuantity(1);
  };

  return (
    <details className="rounded border border-slate-200 p-3 dark:border-slate-700">
      <summary className="cursor-pointer font-semibold">{t('inventoryTitle')}</summary>
      <div className="mt-3 space-y-3">
        <form className="flex flex-wrap items-end gap-2" onSubmit={async (event) => {
          event.preventDefault();
          if (!validInventoryEntry(draft) || busy) return;
          setBusy(true);
          const success = await onSave(draft);
          setBusy(false);
          setSaved(success);
          if (success) reset();
        }}>
          <label className="grid min-w-0 flex-1 gap-1">
            {t('inventoryName')}
            <input className={input} value={query} maxLength={CART_MAX_QUERY_LENGTH} readOnly={editing} disabled={busy}
              onChange={(event) => { setQuery(event.target.value); setSaved(false); }} />
          </label>
          <label className="grid gap-1">
            {t('inventoryOnHand')}
            <input className={`${input} w-24`} type="number" min="1" max={CART_MAX_QUANTITY} step="1" disabled={busy}
              value={Number.isNaN(quantity) ? '' : quantity} onChange={(event) => {
                setQuantity(event.target.valueAsNumber);
                setSaved(false);
              }} />
          </label>
          <button type="submit" className={button} disabled={busy || !validInventoryEntry(draft)}>{t('inventorySave')}</button>
          {editing && <button type="button" className={button} onClick={reset}>{t('watchCancel')}</button>}
        </form>
        {saved && !error && <p role="status">{t('inventorySaved')}</p>}
        {entries.length === 0 && !error && <p>{t('inventoryEmpty')}</p>}
        {entries.length > 0 && (
          <ul className="max-h-40 divide-y divide-slate-200 overflow-auto dark:divide-slate-700">
            {entries.map((entry) => (
              <li key={entry.query} className="flex flex-wrap items-center justify-between gap-1 py-1">
                <span className="min-w-0 break-words">{entry.query} · {entry.quantity} {t('cartQuantity')}</span>
                <div className="flex flex-wrap gap-1">
                  <button type="button" className={button} aria-label={`${t('inventoryEdit')} · ${entry.query}`} disabled={busy} onClick={() => {
                    setQuery(entry.query);
                    setQuantity(entry.quantity);
                    setEditing(true);
                    setSaved(false);
                  }}>{t('inventoryEdit')}</button>
                  <button type="button" className={button} aria-label={`${t('inventoryRemove')} · ${entry.query}`} disabled={busy} onClick={async () => {
                    setSaved(false);
                    setBusy(true);
                    if (await onRemove(entry.query) && entry.query === query) reset();
                    setBusy(false);
                  }}>{t('inventoryRemove')}</button>
                </div>
              </li>
            ))}
          </ul>
        )}
        <InventoryHistory movements={movements} />
      </div>
    </details>
  );
}
