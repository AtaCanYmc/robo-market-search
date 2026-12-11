import { useEffect, useState } from 'react';
import { useTheme } from '../context/ThemeContext';
import { watchApi } from '../services/api';
import type { WatchNotification, WatchObservation, WatchOffer } from '../types';

const panel = 'space-y-3 rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-[#131822]';
const button = 'rounded border border-slate-300 px-3 py-1.5 disabled:opacity-50 dark:border-slate-700';
const money = new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' });

function date(time: number, lang: string): string {
  return new Date(time * 1000).toLocaleString(lang, { dateStyle: 'short', timeStyle: 'short' });
}

function OfferCard({ offer, refresh }: { offer: WatchOffer; refresh: () => Promise<void> }) {
  const { t, lang } = useTheme();
  const [targetPrice, setTargetPrice] = useState(offer.target_price?.toString() ?? '');
  const [open, setOpen] = useState(false);
  const [history, setHistory] = useState<WatchObservation[] | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(false);
  const [removePending, setRemovePending] = useState(false);

  useEffect(() => {
    if (!open) return;
    let active = true;
    watchApi.history(offer.id).then((rows) => {
      if (active) setHistory(rows);
    }).catch(() => {
      if (active) setError(true);
    });
    return () => { active = false; };
  }, [offer.id, offer.checked_at, open]);

  const mutate = async (action: () => Promise<void>) => {
    setSaving(true);
    setError(false);
    try {
      await action();
      await refresh();
    } catch {
      setError(true);
    } finally {
      setSaving(false);
    }
  };
  const stockLabel = (stock: boolean | null) => t(stock === null ? 'watchUnknown' : stock ? 'inStock' : 'outOfStock');

  return (
    <article className={panel}>
      <header>
        <a href={offer.url} target="_blank" rel="noreferrer" className="font-semibold underline">{offer.title}</a>
        <p>{offer.store} · {offer.price === null ? t('watchUnknown') : money.format(offer.price)} · {stockLabel(offer.in_stock)}</p>
        <p className="text-slate-600 dark:text-slate-400">
          {offer.observed_at === null ? t('watchNoObservations') : `${t('watchLastObservation')} ${date(offer.observed_at, lang)}`}
          {offer.checked_at !== null && offer.checked_at !== offer.observed_at && ` · ${t('watchUnverified')}`}
        </p>
      </header>
      <form className="flex flex-wrap items-end gap-2" onSubmit={(event) => {
        event.preventDefault();
        void mutate(() => watchApi.target(offer.id, targetPrice ? Number(targetPrice) : null));
      }}>
        <label className="grid gap-1">
          {t('watchTarget')}
          <input type="number" min="0.01" max="1000000000" step="0.01" value={targetPrice} onChange={(event) => setTargetPrice(event.target.value)}
            className="w-32 rounded border border-slate-300 bg-transparent p-1.5 dark:border-slate-700" />
        </label>
        <button type="submit" disabled={saving} className={button}>{t('watchSaveTarget')}</button>
        <button type="button" className={button} aria-expanded={open} onClick={() => setOpen(!open)}>{t('watchHistory')}</button>
        {!removePending && <button type="button" className={button} onClick={() => setRemovePending(true)}>{t('watchRemove')}</button>}
      </form>
      {removePending && (
        <div className="flex flex-wrap items-center gap-2">
          <span>{t('watchRemovePrompt')}</span>
          <button type="button" disabled={saving} className={button} onClick={() => void mutate(() => watchApi.remove(offer.id))}>{t('watchRemove')}</button>
          <button type="button" className={button} onClick={() => setRemovePending(false)}>{t('watchCancel')}</button>
        </div>
      )}
      {error && <p role="alert">{t('watchError')}</p>}
      {open && history?.length === 0 && <p>{t('watchNoObservations')}</p>}
      {open && history && history.length > 0 && (
        <div className="max-h-52 overflow-auto">
          <table className="w-full text-left">
            <caption className="text-left font-semibold">{t('watchHistory')}</caption>
            <thead><tr><th scope="col">{t('watchDate')}</th><th scope="col">{t('thUnitPrice')}</th><th scope="col">{t('thStockStatus')}</th></tr></thead>
            <tbody>
              {history.map((row) => (
                <tr key={row.observed_at}>
                  <td>{date(row.observed_at, lang)}</td>
                  <td>{row.price === null ? t('watchUnknown') : money.format(row.price)}</td>
                  <td>{stockLabel(row.in_stock)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </article>
  );
}

export function WatchlistTab({ notifications, onRead }: {
  notifications: WatchNotification[];
  onRead: (id: number) => Promise<void>;
}) {
  const { t, lang } = useTheme();
  const [offers, setOffers] = useState<WatchOffer[] | null>(null);
  const [error, setError] = useState(false);

  const refresh = async () => {
    setOffers(await watchApi.offers());
    setError(false);
  };

  useEffect(() => {
    const load = () => void refresh().catch(() => setError(true));
    load();
    const timer = window.setInterval(load, 30_000);
    return () => window.clearInterval(timer);
  }, []);

  return (
    <div className="mx-auto max-w-4xl space-y-4 text-sm text-slate-900 dark:text-slate-100">
      <h1 className="text-lg font-bold">{t('navWatchlist')}</h1>
      <section className={panel} aria-live="polite">
        <h2 className="font-semibold">{t('watchNotifications')}</h2>
        {notifications.length === 0 && <p>{t('watchNoNotifications')}</p>}
        <ul className="max-h-56 divide-y divide-slate-200 overflow-auto dark:divide-slate-800">
          {notifications.map((alert) => (
            <li key={alert.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <div>
                <p className={alert.is_read ? '' : 'font-semibold'}>
                  {t(alert.kind === 'restock' ? 'watchRestocked' : 'watchTargetReached')} · {alert.title}
                  {alert.price !== null && ` · ${money.format(alert.price)}`}
                </p>
                <p className="text-xs">{date(alert.observed_at, lang)}</p>
              </div>
              {!alert.is_read && <button type="button" className={button} onClick={() => void onRead(alert.id).catch(() => setError(true))}>{t('watchRead')}</button>}
            </li>
          ))}
        </ul>
      </section>
      {error && <p role="alert">{t('watchError')}</p>}
      {offers?.length === 0 && <p>{t('watchEmpty')}</p>}
      {offers?.map((offer) => <OfferCard key={offer.id} offer={offer} refresh={refresh} />)}
    </div>
  );
}
