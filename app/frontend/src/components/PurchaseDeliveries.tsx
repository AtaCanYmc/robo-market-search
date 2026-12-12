import { useState } from 'react';
import { useTheme } from '../context/ThemeContext';
import { deliveryLineBalance, ORDER_REFERENCE_LIMIT } from '../cart/inventory';
import type { Delivery, DeliveryAction, DeliveryLine, DeliveryOperation, DeliveryOutcome } from '../cart/inventory';
import type { CartStoreGroup } from '../types';

const button = 'rounded border border-slate-300 px-2.5 py-1.5 font-semibold disabled:opacity-50 dark:border-slate-700';

export function RegisterPurchase({ group, onRegister }: {
  group: CartStoreGroup;
  onRegister: (store: string, reference: string, lines: DeliveryLine[]) => Promise<DeliveryOutcome | null>;
}) {
  const { t } = useTheme();
  const [reference, setReference] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<DeliveryOutcome | null>(null);
  const [error, setError] = useState(false);

  return (
    <form className="flex flex-wrap items-end gap-2" onSubmit={async (event) => {
      event.preventDefault();
      if (!reference.trim() || busy) return;
      const lines = group.items.flatMap(({ query, quantity, product }) => product ? [{ query, quantity, title: product.name }] : []);
      if (lines.length === 0 || lines.length !== group.items.length) return;
      setBusy(true);
      const outcome = await onRegister(group.store, reference, lines);
      setMessage(outcome);
      setError(!outcome);
      setBusy(false);
    }}>
      <label className="grid min-w-0 flex-1 gap-1">
        {t('deliveryReference')} · {group.store}
        <input
          className="min-w-0 rounded border border-slate-300 bg-white p-1.5 dark:border-slate-700 dark:bg-[#0B0F17]"
          maxLength={ORDER_REFERENCE_LIMIT}
          value={reference}
          disabled={busy}
          onChange={(event) => { setReference(event.target.value); setMessage(null); setError(false); }}
        />
      </label>
      <button type="submit" className={button} disabled={!reference.trim() || busy}>{t('deliveryRegister')}</button>
      {message && <p role="status" className="w-full">{t(message === 'registered' ? 'deliveryRegistered' : 'deliveryDuplicate')}</p>}
      {error && <p role="alert" className="w-full">{t('deliveryError')}</p>}
    </form>
  );
}

type ApplyLine = (store: string, orderReference: string, index: number, operation: DeliveryOperation) => Promise<DeliveryOutcome | null>;

function PurchaseLine({ delivery, index, onApply, canRecord }: {
  delivery: Delivery;
  index: number;
  onApply: ApplyLine;
  canRecord: boolean;
}) {
  const { t } = useTheme();
  const line = delivery.lines[index];
  const { received, remaining, cancelled, returned, returnable } = deliveryLineBalance(delivery, line);
  const [kind, setKind] = useState<DeliveryAction>(remaining > 0 ? 'receive' : 'return');
  const [reference, setReference] = useState('');
  const [quantity, setQuantity] = useState<number | ''>('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<DeliveryOutcome | null>(null);
  const limit = kind === 'return' ? returnable : remaining;
  const valid = reference.trim().length > 0 && typeof quantity === 'number' && Number.isInteger(quantity)
    && quantity > 0 && quantity <= limit;
  const labels = {
    receive: { button: t('deliveryConfirm'), reference: t('deliveryReceiptReference'), quantity: t('deliveryIncomingQuantity') },
    cancel: { button: t('deliveryCancelLine'), reference: t('deliveryCancelReference'), quantity: t('deliveryCancelQuantity') },
    return: { button: t('deliveryReturnLine'), reference: t('deliveryReturnReference'), quantity: t('deliveryReturnQuantity') },
  };
  const feedback = {
    received: t('deliveryReceived'),
    already_received: t('deliveryAlreadyReceived'),
    cancelled: t('deliveryCancelled'),
    returned: t('deliveryReturned'),
    already_adjusted: t('deliveryAlreadyAdjusted'),
    exceeds_remaining: t('deliveryExceedsRemaining'),
    exceeds_returnable: t('deliveryExceedsReturnable'),
    insufficient_inventory: t('deliveryInsufficientInventory'),
  };
  const overLimit = quantity !== '' && quantity > limit && limit > 0;
  const warning = overLimit
    ? feedback[kind === 'return' ? 'exceeds_returnable' : 'exceeds_remaining']
    : message === 'exceeds_remaining' || message === 'exceeds_returnable' || message === 'insufficient_inventory'
      ? feedback[message]
      : null;

  return (
    <li className="space-y-1 py-2">
      <p className="font-medium">{index + 1}. {line.title}</p>
      <p>{t('deliveryOrdered')} {line.quantity} · {t('deliveryReceivedQuantity')} {received} · {t('deliveryRemaining')} {remaining}</p>
      {(cancelled > 0 || returned > 0) && <p>{t('deliveryCancelledQuantity')} {cancelled} · {t('deliveryReturnedQuantity')} {returned}</p>}
      {((line.receipts?.length ?? 0) > 0 || (line.adjustments?.length ?? 0) > 0) && (
        <ul className="list-disc pl-4">
          {line.receipts?.map((receipt) => <li key={`receive-${receipt.reference}`}>{receipt.reference} · {receipt.quantity} {t('cartQuantity')}</li>)}
          {line.adjustments?.map(({ kind: action, reference: ref, quantity: count }) => (
            <li key={`${action}-${ref}`}>{labels[action].button} · {ref} · {count} {t('cartQuantity')}</li>
          ))}
        </ul>
      )}
      {canRecord && (remaining > 0 || returnable > 0) && (
        <form
          className="flex flex-wrap items-end gap-2"
          aria-label={`${delivery.store} · ${delivery.reference} · ${index + 1}. ${line.title}`}
          onSubmit={async (event) => {
            event.preventDefault();
            if (!valid || busy) return;
            setBusy(true);
            const outcome = await onApply(delivery.store, delivery.reference, index, { kind, reference, quantity });
            setMessage(outcome);
            if (outcome === 'received' || outcome === 'cancelled' || outcome === 'returned') {
              setQuantity('');
              setReference('');
            }
            setBusy(false);
          }}
        >
          <label className="grid gap-1">
            {t('deliveryAction')}
            <select
              className="rounded border border-slate-300 bg-white p-1.5 dark:border-slate-700 dark:bg-[#0B0F17]"
              value={kind} disabled={busy}
              onChange={(event) => {
                setKind(event.target.value as DeliveryAction);
                setReference('');
                setQuantity('');
                setMessage(null);
              }}>
              <option value="receive" disabled={remaining === 0}>{labels.receive.button}</option>
              <option value="cancel" disabled={remaining === 0}>{labels.cancel.button}</option>
              <option value="return" disabled={returnable === 0}>{labels.return.button}</option>
            </select>
          </label>
          {limit > 0 && (
            <>
              <label className="grid min-w-0 flex-1 gap-1">
                {labels[kind].reference}
                <input className="min-w-0 rounded border border-slate-300 bg-transparent p-1.5 dark:border-slate-700"
                  maxLength={ORDER_REFERENCE_LIMIT} value={reference} disabled={busy}
                  onChange={(event) => { setReference(event.target.value); setMessage(null); }} />
              </label>
              <label className="grid gap-1">
                {labels[kind].quantity}
                <input className="w-24 rounded border border-slate-300 bg-transparent p-1.5 dark:border-slate-700"
                  type="number" min="1" max={limit} step="1" value={quantity} disabled={busy} onChange={(event) => {
                    const value = event.target.valueAsNumber;
                    setQuantity(Number.isNaN(value) ? '' : value);
                    setMessage(null);
                  }} />
              </label>
              <button type="submit" className={button} disabled={!valid || busy}>{labels[kind].button}</button>
            </>
          )}
        </form>
      )}
      {warning && <p role="alert">{warning}</p>}
      {(message === 'received' || message === 'already_received' || message === 'cancelled'
        || message === 'returned' || message === 'already_adjusted') && <p role="status">{feedback[message]}</p>}
    </li>
  );
}

export function PurchaseDeliveries({ deliveries, onApply, error, canRecord }: {
  deliveries: Delivery[];
  onApply: ApplyLine;
  error: boolean;
  canRecord: boolean;
}) {
  const { t, lang } = useTheme();

  return (
    <details className="rounded border border-slate-200 p-3 dark:border-slate-700">
      <summary className="cursor-pointer font-semibold">{t('deliveriesTitle')}</summary>
      <div className="mt-3 space-y-2">
        {!canRecord && <p>{t('deliveryLockUnavailable')}</p>}
        {error && <p role="alert">{t('deliveryError')}</p>}
        {deliveries.length === 0 && <p>{t('deliveryEmpty')}</p>}
        <ul className="space-y-2">
          {deliveries.map((delivery) => (
            <li key={JSON.stringify([delivery.store, delivery.reference])} className="space-y-1 border-t border-slate-200 pt-2 dark:border-slate-700">
              <p className="break-words font-semibold">{delivery.store} · {delivery.reference}</p>
              {delivery.receivedAt !== null
                ? <p>{t('deliveryDone')} · {new Date(delivery.receivedAt).toLocaleString(lang)}</p>
                : delivery.lines.every((line) => deliveryLineBalance(delivery, line).remaining === 0)
                  && <p>{t('deliveryClosed')}</p>}
              <ul className="divide-y divide-slate-200 dark:divide-slate-700">
                {delivery.lines.map((_, index) => <PurchaseLine key={index} delivery={delivery}
                  index={index} onApply={onApply} canRecord={canRecord} />)}
              </ul>
            </li>
          ))}
        </ul>
      </div>
    </details>
  );
}
