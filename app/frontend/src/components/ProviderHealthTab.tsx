import { useEffect, useState } from 'react';
import { useTheme } from '../context/ThemeContext';
import { api } from '../services/api';
import { useProviders } from '../context/ProviderContext';
import { providerLabel } from '../providers/catalog';
import type { ProviderHealth, SupplierReliability } from '../types';

export function ProviderHealthTab() {
  const { t, lang } = useTheme();
  const { stores: catalog, loading: catalogLoading, failed: catalogFailed, refresh } = useProviders();
  const [stores, setStores] = useState<ProviderHealth[]>([]);
  const [reliability, setReliability] = useState<Record<string, SupplierReliability>>({});
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function refresh() {
      try {
        const next = await api.providerHealth(controller.signal);
        if (controller.signal.aborted) return;
        setStores(next);
        setFailed(false);
        try {
          const scores = await api.providerReliability(controller.signal);
          if (!controller.signal.aborted) {
            setReliability(Object.fromEntries(scores.map((s) => [s.provider, s])));
          }
        } catch {
          // Reliability score is optional telemetry; keep health cards visible if unavailable
        }
      } catch {
        if (!controller.signal.aborted) setFailed(true);
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(refresh, 5000);
      }
    }
    void refresh();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, []);

  const number = new Intl.NumberFormat(lang, { maximumFractionDigits: 1 });
  const percent = new Intl.NumberFormat(lang, { style: 'percent', maximumFractionDigits: 1 });
  const date = new Intl.DateTimeFormat(lang, { dateStyle: 'short', timeStyle: 'medium' });

  return (
    <section className="space-y-4" aria-labelledby="provider-health-title">
      <header>
        <h1 id="provider-health-title">{t('navProviderHealth')}</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">{t('providerHealthWindow')}</p>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{lang === 'tr'
          ? 'Sunucuda etkinleştirilen mağaza eklentileri arama ve sepet ekranlarına otomatik eklenir.'
          : 'Store plugins enabled on the server appear automatically in search and cart views.'}</p>
        <button type="button" onClick={refresh} disabled={catalogLoading} className="mt-2 text-sm underline disabled:opacity-50">
          {lang === 'tr' ? 'Mağaza listesini yenile' : 'Refresh store list'}
        </button>
        {catalogFailed && <p role="status" className="text-sm">{lang === 'tr' ? 'Mağaza listesi güncellenemedi.' : 'The store list could not be refreshed.'}</p>}
      </header>
      {failed && <p role="status" className="text-sm text-red-700 dark:text-red-300">{t('providerHealthUnavailable')}</p>}
      {!failed && stores.length === 0 && <p role="status" className="text-sm">{t('providerHealthLoading')}</p>}
      <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {stores.map((store) => {
          const circuitLabel = {
            closed: t('providerHealthClosed'),
            open: t('providerHealthOpen'),
            half_open: t('providerHealthHalfOpen'),
          }[store.circuit];
          const outcome = {
            success: t('providerHealthLastOk'),
            failure: t('providerHealthLastFailed'),
            skipped: t('providerHealthLastSkipped'),
          };
          return (
            <li key={store.provider} className="min-w-0 rounded-xl border border-slate-300 bg-white p-4 dark:border-slate-700 dark:bg-slate-900">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <h3 className="font-semibold">{providerLabel(catalog, store.provider)}</h3>
                <span className={store.circuit === 'closed' ? 'text-xs text-slate-600 dark:text-slate-300' : 'text-xs text-amber-800 dark:text-amber-300'}>
                  {circuitLabel}
                </span>
              </div>
              <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
                {store.last_outcome ? outcome[store.last_outcome] : t('providerHealthNoData')}
              </p>
              <dl className="mt-3 grid grid-cols-[1fr_auto] gap-x-2 gap-y-1 text-sm">
                <dt>{t('providerHealthSuccess')}</dt><dd>{store.success_rate === null ? '—' : percent.format(store.success_rate)}</dd>
                <dt>{t('providerHealthLatency')}</dt><dd>{store.average_latency_ms === null ? '—' : `${number.format(store.average_latency_ms)} ms`}</dd>
                <dt>{t('providerHealthAttempts')}</dt><dd>{store.successes + store.failures}</dd>
                <dt>{t('providerHealthSkipped')}</dt><dd>{store.skipped}</dd>
                {reliability[store.provider] && (
                  <>
                    <dt>{lang === 'tr' ? 'Güvenilirlik' : 'Reliability'}</dt>
                    <dd>
                      {reliability[store.provider].score === null
                        ? '—'
                        : `${number.format(reliability[store.provider].score!)} / 100 (${reliability[store.provider].grade})`}
                    </dd>
                  </>
                )}
                {store.error_counts && Object.keys(store.error_counts).length > 0 && (
                  <>
                    <dt>{lang === 'tr' ? 'Hata türleri' : 'Error kinds'}</dt>
                    <dd className="text-xs">
                      {Object.entries(store.error_counts)
                        .map(([k, v]) => `${k}: ${v}`)
                        .join(', ')}
                    </dd>
                  </>
                )}
                <dt>{t('providerHealthLast')}</dt>
                <dd>{store.last_attempt_at === null ? '—' : date.format(store.last_attempt_at * 1000)}</dd>
              </dl>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
