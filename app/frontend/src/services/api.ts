import {
  SearchResponse,
  BatchSearchResponse,
  ProviderListResponse,
  ProviderHealth,
  OptimizationResponse,
  OptimizeRequest,
  ShippingRule,
  AgentResponse,
  AlternativesResponse,
  Product,
  WatchOffer,
  WatchObservation,
  WatchNotification,
} from '../types';

const LOCAL_BACKEND = 'http://127.0.0.1:8000';

const BASE_URL = import.meta.env.VITE_API_URL || (import.meta.env.DEV ? '' : LOCAL_BACKEND);
const API_BASE = `${BASE_URL}/api/v1`;
const HEALTH_URL = `${BASE_URL}/health`;

async function fetchJSON<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!res.ok) {
    const errorBody = await res.json().catch(() => ({}));
    const detail = typeof errorBody.detail === 'string' ? errorBody.detail : undefined;
    throw new Error(errorBody.message || detail || `HTTP ${res.status}: ${res.statusText}`);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  providerHealth: (signal?: AbortSignal) => fetchJSON<ProviderHealth[]>('/providers/health', { signal }),

  checkHealth: async (signal?: AbortSignal) => {
    return fetchJSON<{ status: string; version: string }>(new URL(HEALTH_URL, window.location.origin).href, { signal });
  },

  search: async (
    query: string,
    limit: number = 10,
    sort_by_price: boolean = true,
    use_cache: boolean = true,
    signal?: AbortSignal
  ): Promise<SearchResponse> => {
    return fetchJSON<SearchResponse>('/search', {
      method: 'POST',
      signal,
      body: JSON.stringify({
        query,
        limit,
        sort_by_price,
        use_cache,
      }),
    });
  },

  batchSearch: async (queries: string[], limit: number = 5): Promise<BatchSearchResponse> => {
    return fetchJSON<BatchSearchResponse>('/search/batch', {
      method: 'POST',
      body: JSON.stringify({
        queries,
        limit,
      }),
    });
  },

  alternatives: (identifier: string, supply_v: number | null, required_quantity: number) => fetchJSON<AlternativesResponse>('/alternatives', {
    method: 'POST',
    body: JSON.stringify({ identifier, supply_v, required_quantity }),
  }),

  getProviders: async (signal?: AbortSignal): Promise<ProviderListResponse> => {
    return fetchJSON<ProviderListResponse>('/providers', { signal });
  },

  searchProvider: async (provider: string, query: string, limit?: number): Promise<SearchResponse> => {
    return fetchJSON<SearchResponse>(`/providers/${provider}`, {
      method: 'POST',
      body: JSON.stringify({
        query,
        limit,
      }),
    });
  },

  getCartShipping: () => fetchJSON<Record<string, ShippingRule>>('/optimize/shipping'),

  optimizeCart: async (request: OptimizeRequest): Promise<OptimizationResponse> => {
    return fetchJSON<OptimizationResponse>('/optimize', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  },

  analyzeAgent: async (
    prompt: string,
    project_type?: string,
    api_key?: string,
    provider?: string,
    model_name?: string,
    base_url?: string
  ): Promise<AgentResponse> => {
    return fetchJSON<AgentResponse>('/agent/analyze', {
      method: 'POST',
      body: JSON.stringify({
        prompt,
        project_type,
        api_key,
        provider,
        model_name,
        base_url,
      }),
    });
  },
};


const watchKeyStorage = 'ROBO_WATCH_KEY';

function watchHeaders(create = false): Record<string, string> | undefined {
  let key = localStorage.getItem(watchKeyStorage);
  if (!key && create) {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    bytes[6] = (bytes[6] & 15) | 64;
    bytes[8] = (bytes[8] & 63) | 128;
    const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('');
    key = `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
    localStorage.setItem(watchKeyStorage, key);
  }
  return key ? { 'X-Watch-Key': key } : undefined;
}

export const watchApi = {
  save: (product: Product, query: string) => fetchJSON<{ id: number }>('/watchlist/offers', {
    method: 'POST',
    headers: watchHeaders(true),
    body: JSON.stringify({ store: product.store.toLowerCase(), url: product.url, title: product.title, query }),
  }),
  offers: () => {
    const headers = watchHeaders();
    return headers ? fetchJSON<WatchOffer[]>('/watchlist/offers', { headers }) : Promise.resolve([]);
  },
  notifications: () => {
    const headers = watchHeaders();
    return headers ? fetchJSON<WatchNotification[]>('/watchlist/notifications', { headers }) : Promise.resolve([]);
  },
  history: (id: number) => fetchJSON<WatchObservation[]>(`/watchlist/offers/${id}/history`, { headers: watchHeaders() }),
  target: (id: number, target_price: number | null) => fetchJSON<void>(`/watchlist/offers/${id}`, {
    method: 'PATCH', headers: watchHeaders(), body: JSON.stringify({ target_price }),
  }),
  remove: (id: number) => fetchJSON<void>(`/watchlist/offers/${id}`, {
    method: 'DELETE', headers: watchHeaders(),
  }),
  read: (id: number) => fetchJSON<void>(`/watchlist/notifications/${id}/read`, {
    method: 'POST', headers: watchHeaders(),
  }),
};
