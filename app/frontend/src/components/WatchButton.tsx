import { useState } from 'react';
import { Bell } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { watchApi } from '../services/api';
import type { Product } from '../types';

export function WatchButton({ product, query }: { product: Product; query: string }) {
  const { t } = useTheme();
  const [status, setStatus] = useState<'idle' | 'saving' | 'saved' | 'error'>('idle');
  const label = t(status === 'saved' ? 'watchSaved' : status === 'error' ? 'watchError' : 'watchSave');
  return (
    <span className="inline-flex shrink-0 flex-col items-center gap-1 align-middle">
      <button
        type="button"
        title={label}
        aria-label={label}
        disabled={status === 'saving' || status === 'saved'}
        className="watch-control inline-flex h-11 w-11 shrink-0 items-center justify-center rounded border border-slate-300 text-slate-700 disabled:text-slate-500 dark:border-slate-700 dark:text-slate-300"
        onClick={async () => {
          setStatus('saving');
          try {
            await watchApi.save(product, query);
            setStatus('saved');
          } catch {
            setStatus('error');
          }
        }}
      >
        <Bell className="h-3.5 w-3.5" aria-hidden="true" />
      </button>
      {status === 'saved' && <span role="status" className="sr-only">{label}</span>}
      {status === 'error' && <span role="alert" className="max-w-24 whitespace-normal text-xs text-red-700 dark:text-red-300">{label}</span>}
    </span>
  );
}
