import { useId, useRef, useState } from 'react';
import { useTheme } from '../context/ThemeContext';
import { api } from '../services/api';
import type { AlternativeComponent, AlternativesResponse } from '../types';

const button = 'rounded border border-slate-300 px-2.5 py-1.5 text-xs font-semibold text-blue-700 disabled:opacity-50 dark:border-slate-700 dark:text-blue-300';
const input = 'min-w-0 rounded border border-slate-300 bg-transparent p-2 dark:border-slate-700';
const money = new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' });

function ComponentSpecs({ component }: { component: AlternativeComponent }) {
  const { t } = useTheme();
  return (
    <>
      <p>{component.manufacturer} · {component.package} · {component.logic} · {component.min_supply_v}–{component.max_supply_v} V</p>
      <a href={component.datasheet_url} target="_blank" rel="noreferrer" className="text-blue-700 underline dark:text-blue-300">
        {t('altDatasheet')}
      </a>
      <details>
        <summary>{t('altPinout')}</summary>
        <ol className="grid list-decimal grid-cols-2 pl-6 font-mono">
          {component.pinout.map((name, index) => <li key={index}>{name}</li>)}
        </ol>
      </details>
    </>
  );
}

export function AlternativeButton({ part, quantity = 1, onSelect }: {
  part: string;
  quantity?: number;
  onSelect?: (mpn: string) => void;
}) {
  const { t } = useTheme();
  const modal = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const [identifier, setIdentifier] = useState(part.slice(0, 300));
  const [voltage, setVoltage] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  const [result, setResult] = useState<AlternativesResponse | null>(null);

  const messages = {
    unknown_part: t('altUnknown'),
    ambiguous_part: t('altAmbiguous'),
    voltage_outside_reference: t('altVoltageMismatch'),
    no_match: t('altNoMatch'),
    matched: '',
  };
  const uncertainties = {
    board_supply: t('altBoardSupply'),
    logic_thresholds: t('altLogicThresholds'),
    output_drive: t('altOutputDrive'),
    timing: t('altTiming'),
    temperature: t('altTemperature'),
    footprint_tolerances: t('altFootprint'),
  };

  async function compare() {
    setLoading(true);
    setResult(null);
    setError(false);
    try {
      setResult(await api.alternatives(identifier, voltage === '' ? null : Number(voltage), quantity));
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <button type="button" className={button} onClick={() => modal.current?.showModal()}>{t('altOpen')}</button>
      <dialog ref={modal} aria-labelledby={titleId}
        className="m-auto max-h-[85vh] w-[min(94vw,36rem)] overflow-auto rounded-lg bg-white p-4 text-left text-sm text-slate-900 backdrop:bg-black/50 dark:bg-[#131822] dark:text-slate-100">
        <header className="mb-3 flex items-start justify-between gap-2">
          <h2 id={titleId} className="font-bold">{t('altOpen')}</h2>
          <form method="dialog"><button className={button}>{t('altClose')}</button></form>
        </header>
        <form className="space-y-2" onSubmit={(event) => {
          event.preventDefault();
          void compare();
        }}>
          <label className="grid gap-1">
            {t('altPartCode')}
            <input className={input} value={identifier} maxLength={300} required disabled={loading}
              onChange={(event) => { setIdentifier(event.target.value); setResult(null); }} />
          </label>
          <label className="grid gap-1">
            {t('altVoltage')}
            <input className={input} type="number" min="0.01" max="100" step="any" value={voltage} disabled={loading}
              onChange={(event) => { setVoltage(event.target.value); setResult(null); }} />
          </label>
          <button type="submit" className={button} disabled={!identifier.trim() || loading}>{t(loading ? 'altChecking' : 'altCompare')}</button>
        </form>
        <div className="mt-4 space-y-3" aria-live="polite" aria-busy={loading}>
          {error && <p role="alert">{t('altError')}</p>}
          {result && messages[result.status] && <p>{messages[result.status]}</p>}
          {result?.reference && (
            <section>
              <h3 className="font-semibold">{t('altReference')} · {result.reference.mpn}</h3>
              <ComponentSpecs component={result.reference} />
            </section>
          )}
          {result?.candidates.map(({ component, stock_status, offers }) => (
            <section key={component.mpn} className="space-y-1 rounded border border-slate-200 p-3 dark:border-slate-700">
              <h3 className="font-semibold">{component.mpn}</h3>
              <ComponentSpecs component={component} />
              {stock_status === 'lookup_failed' && <p>{t('altStockError')}</p>}
              {stock_status === 'unverified' && <p>{t('altStockUnknown')}</p>}
              {offers.length > 0 && (
                <>
                  <h4 className="font-medium">{t('altStockFound')}</h4>
                  <ul className="space-y-1">
                    {offers.map((offer) => (
                      <li key={`${offer.store}-${offer.url}`} className="break-words">
                        <a href={offer.url} target="_blank" rel="noreferrer" className="underline">{offer.title}</a>
                        {' · '}{offer.store}{' · '}{money.format(offer.price)}{' · '}
                        {offer.stock_quantity === null ? t('altStockCountUnknown') : `${offer.stock_quantity} ${t('cartQuantity')}`}
                      </li>
                    ))}
                  </ul>
                  {onSelect && (
                    <button type="button" className={button} onClick={() => {
                      modal.current?.close();
                      onSelect(component.mpn);
                    }}>
                      {t('altUseInCart')} · {component.mpn}
                    </button>
                  )}
                </>
              )}
            </section>
          ))}
          {result && result.uncertainties.length > 0 && (
            <section>
              <h3 className="font-semibold">{t('altUncertainties')}</h3>
              <ul className="list-disc pl-5">
                {result.uncertainties.map((field) => <li key={field}>{uncertainties[field]}</li>)}
              </ul>
            </section>
          )}
        </div>
      </dialog>
    </>
  );
}
