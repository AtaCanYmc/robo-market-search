import React, { useEffect, useState } from 'react';
import { Calculator, Download, Loader2, Plus, RotateCcw, Sliders, Trash2 } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { api } from '../services/api';
import { useProviders } from '../context/ProviderContext';
import { activeShippingOverrides, providerLabel, readShippingOverrides } from '../providers/catalog';
import { CART_MAX_LINES, CART_MAX_QUANTITY, CART_MAX_QUERY_LENGTH } from '../cart/bom';
import { buildCartCsv, recommendedGroups } from '../cart/export';
import { downloadCsv } from '../cart/csv';
import {
  allocateInventory, applyDeliveryLineOperation, INVENTORY_KEY, readInventoryState, registerDelivery,
  removeInventoryEntry, saveInventoryEntry, withInventoryWrite,
} from '../cart/inventory';
import type { DeliveryLine, DeliveryOutcome, InventoryState } from '../cart/inventory';
import { cartRequestItems, importBomRows, newBomId, validBomRows } from '../cart/projects';
import type { CartRow } from '../cart/projects';
import { BomImport } from './BomImport';
import { BomProjects } from './BomProjects';
import { ComponentInventory } from './ComponentInventory';
import { PurchaseDeliveries, RegisterPurchase } from './PurchaseDeliveries';
import { AlternativeButton } from './AlternativeButton';
import type { OptimizationResponse, ShippingRule } from '../types';

const shippingKey = 'ROBO_CART_SHIPPING_OVERRIDES';
const panelClass = 'min-w-0 rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-[#131822]';
const inputClass = 'min-w-0 rounded border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-[#0B0F17]';
const buttonClass = 'inline-flex items-center gap-1.5 rounded bg-blue-600 px-3 py-2 font-semibold text-white hover:bg-blue-700 disabled:opacity-50';
const money = new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' });

function loadShippingOverrides(): Record<string, ShippingRule> {
  try {
    return readShippingOverrides(localStorage.getItem(shippingKey), localStorage.getItem('ROBO_SHIPPING_THRESHOLDS'));
  } catch {
    return {};
  }
}

export const CartOptimizerTab: React.FC = () => {
  const { t, lang } = useTheme();
  const { stores } = useProviders();
  const [items, setItems] = useState<CartRow[]>([
    { id: 'sample-esp32', query: 'ESP32-WROOM', quantity: 1 },
    { id: 'sample-relay', query: '5V Çift Kanal Röle Kartı', quantity: 1 },
    { id: 'sample-oled', query: '0.96 inç OLED Ekran', quantity: 1 },
  ]);
  const [newItem, setNewItem] = useState('');
  const [loading, setLoading] = useState(false);
  const optimizationPending = React.useRef(false);
  const [error, setError] = useState(false);
  const [result, setResult] = useState<OptimizationResponse | null>(null);
  const [defaults, setDefaults] = useState<Record<string, ShippingRule> | null>(null);
  const [overrides, setOverrides] = useState(loadShippingOverrides);
  const [shippingError, setShippingError] = useState(false);
  const [shippingLoading, setShippingLoading] = useState(true);
  const [shippingRevision, setShippingRevision] = useState(0);
  const [showSettings, setShowSettings] = useState(false);
  const [inventoryState, setInventoryState] = useState<InventoryState>({ entries: [], deliveries: [], movements: [] });
  const inventory = inventoryState.entries;
  const [deliveryError, setDeliveryError] = useState(false);
  const deliveryEnabled = Boolean(globalThis.navigator?.locks);
  const [inventoryError, setInventoryError] = useState(false);
  const inventoryRevision = React.useRef(0);
  const { covered, purchases } = allocateInventory(items, inventory);
  const canOptimize = validBomRows(items);
  const fullyCovered = canOptimize && purchases.length === 0;
  const csv = result ? buildCartCsv(result, purchases, lang) : null;

  useEffect(() => {
    const refresh = () => {
      inventoryRevision.current++;
      setResult(null);
      try {
        setInventoryState(readInventoryState(localStorage));
        setInventoryError(false);
      } catch {
        setInventoryState({ entries: [], deliveries: [], movements: [] });
        setInventoryError(true);
      }
    };
    refresh();
    const onStorage = (event: StorageEvent) => {
      if (event.key === null || event.key === INVENTORY_KEY) refresh();
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  const inventoryChanged = () => {
    inventoryRevision.current++;
    setResult(null);
    setError(false);
    setInventoryError(false);
  };

  const changeInventory = async (change: () => void): Promise<boolean> => {
    try {
      await withInventoryWrite(change);
      setInventoryState(readInventoryState(localStorage));
      inventoryChanged();
      return true;
    } catch {
      setInventoryError(true);
      return false;
    }
  };

  const changeDelivery = async (change: () => DeliveryOutcome): Promise<DeliveryOutcome | null> => {
    try {
      const outcome = await withInventoryWrite(change, true);
      setInventoryState(readInventoryState(localStorage));
      if (outcome === 'received' || outcome === 'returned') inventoryChanged();
      setDeliveryError(false);
      return outcome;
    } catch {
      setDeliveryError(true);
      return null;
    }
  };

  const registerPurchase = (store: string, reference: string, lines: DeliveryLine[]) =>
    changeDelivery(() => registerDelivery(localStorage, store, reference, lines));

  useEffect(() => {
    let active = true;
    setShippingLoading(true);
    api.getCartShipping().then((rules) => {
      if (active) { setDefaults(rules); setShippingError(false); }
    }).catch(() => {
      if (active) setShippingError(true);
    }).finally(() => {
      if (active) setShippingLoading(false);
    });
    return () => { active = false; };
  }, [stores, shippingRevision]);

  const saveOverrides = (rules: Record<string, ShippingRule>) => {
    setOverrides(rules);
    setResult(null);
    localStorage.setItem(shippingKey, JSON.stringify(rules));
  };

  const addItem = () => {
    const query = newItem.trim();
    if (!query || items.length >= CART_MAX_LINES) return;
    setItems([...items, { id: newBomId(), query, quantity: 1 }]);
    setNewItem('');
    setResult(null);
  };

  const openRows = (rows: CartRow[]) => {
    setItems(rows);
    setNewItem('');
    setResult(null);
    setError(false);
  };

  const optimize = async (rows: CartRow[]) => {
    if (optimizationPending.current || !validBomRows(rows) || shippingLoading || shippingError || !defaults) return;
    const missing = allocateInventory(rows, inventory).purchases;
    const revision = inventoryRevision.current;
    setError(false);
    setResult(null);
    if (missing.length === 0) return;

    optimizationPending.current = true;
    setLoading(true);
    try {
      const response = await api.optimizeCart({
        items: cartRequestItems(missing),
        shipping_overrides: activeShippingOverrides(overrides, defaults),
      });
      if (revision === inventoryRevision.current) setResult(response);
    } catch {
      if (revision === inventoryRevision.current) setError(true);
    } finally {
      optimizationPending.current = false;
      setLoading(false);
    }
  };

  const selectAlternative = (id: string, mpn: string) => {
    if (!canOptimize || optimizationPending.current) return;
    const rows = items.map((row) => row.id === id
      ? { ...row, originalQuery: row.originalQuery ?? row.query, query: mpn, exact_mpn: true }
      : row);
    setItems(rows);
    void optimize(rows);
  };

  return (
    <div className="mx-auto max-w-4xl space-y-4 text-xs text-slate-900 dark:text-slate-100">
      <header>
        <h1 className="text-lg font-bold">{t('cartTitle')}</h1>
        <p className="text-slate-600 dark:text-slate-400">{t('cartSubtitle')}</p>
      </header>

      {items.some(item => item.id.startsWith('sample-')) && <p className="text-slate-600 dark:text-slate-400">{lang === 'tr' ? 'Başlangıç listesindeki parçalar örnektir. Aramadan önce kendi malzeme listene göre düzenle.' : 'The starter list contains example parts. Edit it for your project before searching.'}</p>}

      <fieldset disabled={loading} className={panelClass}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold">{t('freightTitle')}</h2>
          <div className="flex flex-wrap gap-3">
            <button type="button" onClick={() => saveOverrides({})} disabled={!defaults}>
              <RotateCcw className="mr-1 inline h-3 w-3" aria-hidden="true" />{t('reset')}
            </button>
            <button type="button" onClick={() => setShowSettings(!showSettings)} aria-expanded={showSettings} disabled={!defaults}>
              <Sliders className="mr-1 inline h-3 w-3" aria-hidden="true" />{showSettings ? t('hideSettings') : t('editThresholds')}
            </button>
          </div>
        </div>
        {shippingLoading && <p role="status" className="mt-2 text-sm">{lang === 'tr' ? 'Kargo kuralları yükleniyor…' : 'Loading shipping rules…'}</p>}
        {shippingError && !shippingLoading && <p role="status" className="mt-2 text-sm">{t('cartShippingError')}{' '}
          <button type="button" className="underline" onClick={() => setShippingRevision(value => value + 1)}>{lang === 'tr' ? 'Kargo kurallarını tekrar yükle' : 'Retry shipping rules'}</button>
        </p>}
        {showSettings && defaults && (
          <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Object.keys(defaults).map((id) => {
              const name = providerLabel(stores, id);
              const rule = overrides[id] ?? defaults[id];
              if (!rule) return null;
              return (
                <fieldset key={id} className="space-y-2 rounded border border-slate-200 p-2 dark:border-slate-700">
                  <legend className="px-1 font-semibold">{name}</legend>
                  {([
                    ['free_shipping_min', t('cartFreeShipping')],
                    ['flat_rate', t('cartShippingFee')],
                  ] as const).map(([field, label]) => (
                    <label key={field} className="grid gap-1">
                      {label} (TL)
                      <input
                        className={inputClass}
                        type="number"
                        min="0"
                        step="0.01"
                        value={rule[field]}
                        onChange={(event) => {
                          const value = event.target.valueAsNumber;
                          if (Number.isFinite(value) && value >= 0) {
                            saveOverrides({ ...overrides, [id]: { ...rule, [field]: value } });
                          }
                        }}
                      />
                    </label>
                  ))}
                </fieldset>
              );
            })}
          </div>
        )}
      </fieldset>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <fieldset disabled={loading} className={`${panelClass} space-y-3`}>
          <h2 className="font-semibold">{t('manifestTitle')}</h2>
          <BomProjects rows={items} canSave={canOptimize} onOpen={openRows} />
          <ComponentInventory
            entries={inventory}
            movements={inventoryState.movements}
            error={inventoryError}
            onSave={(entry) => changeInventory(() => saveInventoryEntry(localStorage, entry))}
            onRemove={(query) => changeInventory(() => removeInventoryEntry(localStorage, query))}
          />
          {inventoryError && <p role="alert">{t('inventoryError')}</p>}
          <PurchaseDeliveries
            deliveries={inventoryState.deliveries}
            canRecord={deliveryEnabled}
            error={deliveryError}
            onApply={(store, orderReference, index, operation) =>
              changeDelivery(() => applyDeliveryLineOperation(localStorage, store, orderReference, index, operation))}
          />
          <BomImport onImport={(lines) => openRows(importBomRows(items, lines))} />
          <div className="flex gap-2">
            <input
              type="text"
              className={`${inputClass} flex-1`}
              maxLength={CART_MAX_QUERY_LENGTH}
              value={newItem}
              onChange={(event) => setNewItem(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter') {
                  event.preventDefault();
                  addItem();
                }
              }}
              placeholder={t('addMpnPlaceholder')}
              aria-label={t('addMpnPlaceholder')}
            />
            <button type="button" className={buttonClass} onClick={addItem} disabled={!newItem.trim() || items.length >= CART_MAX_LINES}>
              <Plus className="h-4 w-4" aria-hidden="true" />{t('add')}
            </button>
          </div>

          <ol className="max-h-64 space-y-2 overflow-y-auto">
            {items.map((item, index) => (
              <li key={item.id} className="flex items-center gap-2 rounded bg-slate-50 p-2 dark:bg-[#0B0F17]">
                <span className="min-w-0 flex-1 break-words">
                  {index + 1}. {item.query}
                  {item.exact_mpn && <span className="block text-slate-600 dark:text-slate-400">{t('altSelected')}</span>}
                  {covered[index] > 0 && (
                    <span className="block text-slate-600 dark:text-slate-400">
                      {t('inventoryUsed')} {covered[index]} · {t('inventoryToBuy')} {item.quantity - covered[index]}
                    </span>
                  )}
                </span>
                <input
                  className={`${inputClass} w-20`}
                  aria-label={`${index + 1}. ${item.query} · ${t('cartQuantity')}`}
                  type="number"
                  min="1"
                  max={CART_MAX_QUANTITY}
                  step="1"
                  value={Number.isNaN(item.quantity) ? '' : item.quantity}
                  onChange={(event) => {
                    const quantity = event.target.valueAsNumber;
                    setItems(items.map((line) => line.id === item.id ? { ...line, quantity } : line));
                    setResult(null);
                  }}
                />
                <button type="button" className="inline-flex shrink-0 items-center justify-center p-2" aria-label={`${t('cartRemoveLine')} ${index + 1}. ${item.query}`} onClick={() => {
                  setItems(items.filter(({ id }) => id !== item.id));
                  setResult(null);
                }}>
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ol>

          <button type="button" className={buttonClass} onClick={() => void optimize(items)} disabled={!canOptimize || loading || fullyCovered || shippingLoading || shippingError || !defaults}>
            {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : <Calculator className="h-4 w-4" aria-hidden="true" />}
            {t('optimizeCart')}
          </button>
        </fieldset>

        <section className={`${panelClass} space-y-3`} aria-live="polite" aria-busy={loading}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-semibold">{t('optimizationSummary')}</h2>
            {csv && (
              <button type="button" onClick={() => downloadCsv(csv, lang === 'tr' ? 'robo-market-sepet.csv' : 'robo-market-cart.csv')} className={buttonClass}>
                <Download className="h-4 w-4" aria-hidden="true" />{t('cartDownloadCsv')}
              </button>
            )}
          </div>
          {loading && <p role="status">{t('cartOptimizing')}</p>}
          {error && <p role="alert" className="text-red-700 dark:text-red-300">{t('cartError')}</p>}
          {fullyCovered && <p role="status">{t('inventoryFullyCovered')}</p>}
          {!result && !error && !loading && !fullyCovered && <p>{t('optimizerPrompt')}</p>}
          {result && result.total_cost === null && (
            <>
              <p>{t('cartIncomplete')}</p>
              <ul className="list-disc space-y-1 pl-5">
                {result.details.unassigned_line_indices.map((index) => {
                  const row = purchases[index];
                  return (
                    <li key={row.id} className="space-x-2">
                      <span>{row.bomIndex + 1}. {row.query} · {row.quantity} {t('cartQuantity')}</span>
                      <AlternativeButton
                        part={row.query}
                        quantity={items[row.bomIndex].quantity}
                        onSelect={(mpn) => selectAlternative(row.id, mpn)}
                      />
                      {covered[row.bomIndex] > 0 && <span className="block">{t('inventoryAlternativeWholeLine')}</span>}
                    </li>
                  );
                })}
              </ul>
            </>
          )}
          {result && result.total_cost !== null && (
            <>
              <p>{t('optimalCost')} <strong className="ml-1 text-base">{money.format(result.total_cost)}</strong></p>
              {recommendedGroups(result).map((group) => (
                <div key={group.store} className="space-y-2 rounded bg-slate-50 p-3 dark:bg-[#0B0F17]">
                  <h3 className="font-semibold">{providerLabel(stores, group.store)}</h3>
                  <ul className="space-y-2">
                    {group.items.map(({ product, line_index, query, quantity, price }) => product && (
                      <li key={line_index}>
                        <div>{purchases[line_index].bomIndex + 1}. {query} · {quantity} {t('cartQuantity')}</div>
                        <div className="break-words text-slate-600 dark:text-slate-300">{product.name}</div>
                        <div>{t('cartUnitPrice')} {money.format(product.price)} · {money.format(price)}</div>
                        {product.stock_quantity === null && <div>{t('cartStockUnknown')}</div>}
                      </li>
                    ))}
                  </ul>
                  <p className="border-t border-slate-200 pt-2 dark:border-slate-700">
                    {t('cartSubtotal')} {money.format(group.subtotal)} + {t('cartShippingFee')} {money.format(group.shipping)}
                    {' = '}<strong>{money.format(group.total)}</strong>
                  </p>
                  {deliveryEnabled && <RegisterPurchase group={group} onRegister={registerPurchase} />}
                </div>
              ))}
            </>
          )}
        </section>
      </div>
    </div>
  );
};
