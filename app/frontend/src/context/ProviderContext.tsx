import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { api } from '../services/api';
import { fallbackStores, storeViews } from '../providers/catalog';
import type { StoreView } from '../providers/catalog';

interface ProviderCatalog {
  stores: StoreView[];
  loading: boolean;
  failed: boolean;
  refresh: () => void;
}

const ProviderContext = createContext<ProviderCatalog | undefined>(undefined);

export function ProviderCatalogProvider({ children }: { children: ReactNode }) {
  const [stores, setStores] = useState(fallbackStores);
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const request = useRef<AbortController | null>(null);
  const refresh = useCallback(() => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setLoading(true);
    void api.getProviders(controller.signal).then(response => {
      if (controller.signal.aborted) return;
      if (!response.success || !Array.isArray(response.providers)) throw new Error('Invalid provider catalog');
      setStores(storeViews(response.providers));
      setFailed(false);
    }).catch(() => {
      if (!controller.signal.aborted) setFailed(true);
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
  }, []);

  useEffect(() => {
    refresh();
    window.addEventListener('focus', refresh);
    window.addEventListener('robo:api-online', refresh);
    return () => {
      request.current?.abort();
      window.removeEventListener('focus', refresh);
      window.removeEventListener('robo:api-online', refresh);
    };
  }, [refresh]);

  return <ProviderContext.Provider value={{ stores, loading, failed, refresh }}>{children}</ProviderContext.Provider>;
}

export function useProviders() {
  const catalog = useContext(ProviderContext);
  if (!catalog) throw new Error('useProviders requires ProviderCatalogProvider');
  return catalog;
}
