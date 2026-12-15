import { createRoboMarketClient } from '@robo-market-search/sdk';
import type { paths } from '@robo-market-search/sdk';
import type {
  SearchResponse,
  BatchSearchResponse,
  ProviderListResponse,
  ProviderHealth,
  SupplierReliability,
  OfferForecast,
  WorkspaceSummary,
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
const env = (import.meta as { env?: { VITE_API_URL?: string; DEV?: boolean } }).env;
const BASE_URL = env?.VITE_API_URL || (env?.DEV ? '' : LOCAL_BACKEND);

const watchKeyStorage = 'ROBO_WATCH_KEY';

function defaultGetWatchKey(create = false): string | undefined {
  if (typeof localStorage === 'undefined') return undefined;
  let key = localStorage.getItem(watchKeyStorage);
  if (!key && create) {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    bytes[6] = (bytes[6] & 15) | 64;
    bytes[8] = (bytes[8] & 63) | 128;
    const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('');
    key = `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
    localStorage.setItem(watchKeyStorage, key);
  }
  return key ?? undefined;
}

function unwrap<T>(result: { data?: unknown; error?: unknown; response: Response }): T {
  if (result.error !== undefined || !result.response.ok) {
    const err = (result.error && typeof result.error === 'object' ? result.error : {}) as Record<string, unknown>;
    const message = typeof err.message === 'string' ? err.message : undefined;
    const detail = typeof err.detail === 'string' ? err.detail : undefined;
    throw new Error(message || detail || `HTTP ${result.response.status}: ${result.response.statusText}`);
  }
  if (result.response.status === 204) return undefined as T;
  return result.data as T;
}

export interface ApiServiceOptions {
  baseUrl?: string;
  fetch?: typeof fetch;
  getWatchKey?: (create?: boolean) => string | undefined;
}

export function createApiServices(options: ApiServiceOptions = {}) {
  const client = createRoboMarketClient({
    baseUrl: options.baseUrl ?? BASE_URL,
    ...(options.fetch ? { fetch: options.fetch } : {}),
  });
  const getWatchKey = options.getWatchKey ?? defaultGetWatchKey;

  const watchHeader = (create = false): { 'X-Watch-Key': string } | undefined => {
    const key = getWatchKey(create);
    return key ? { 'X-Watch-Key': key } : undefined;
  };

  const api = {
    providerHealth: async (signal?: AbortSignal): Promise<ProviderHealth[]> =>
      unwrap<ProviderHealth[]>(await client.GET('/api/v1/providers/health', { signal })),

    checkHealth: async (signal?: AbortSignal): Promise<{ status: string; version: string }> =>
      unwrap<{ status: string; version: string }>(await client.GET('/health', { signal })),

    search: async (
      query: string,
      limit: number = 10,
      sort_by_price: boolean = true,
      use_cache: boolean = true,
      signal?: AbortSignal
    ): Promise<SearchResponse> =>
      unwrap<SearchResponse>(
        await client.POST('/api/v1/search', {
          body: { query, limit, sort_by_price, use_cache },
          signal,
        })
      ),

    batchSearch: async (queries: string[], limit: number = 5): Promise<BatchSearchResponse> =>
      unwrap<BatchSearchResponse>(
        await client.POST('/api/v1/search/batch', {
          body: { queries, limit },
        })
      ),

    alternatives: async (
      identifier: string,
      supply_v: number | null,
      required_quantity: number
    ): Promise<AlternativesResponse> =>
      unwrap<AlternativesResponse>(
        await client.POST('/api/v1/alternatives', {
          body: { identifier, supply_v, required_quantity },
        })
      ),

    getProviders: async (signal?: AbortSignal): Promise<ProviderListResponse> =>
      unwrap<ProviderListResponse>(await client.GET('/api/v1/providers/', { signal })),

    searchProvider: async (provider: string, query: string, limit?: number): Promise<SearchResponse> =>
      unwrap<SearchResponse>(
        await client.POST('/api/v1/providers/{provider}', {
          params: { path: { provider } },
          body: { query, limit },
        })
      ),

    getCartShipping: async (): Promise<Record<string, ShippingRule>> =>
      unwrap<Record<string, ShippingRule>>(await client.GET('/api/v1/optimize/shipping')),

    optimizeCart: async (request: OptimizeRequest): Promise<OptimizationResponse> =>
      unwrap<OptimizationResponse>(
        await client.POST('/api/v1/optimize', {
          body: request as unknown as paths['/api/v1/optimize']['post']['requestBody']['content']['application/json'],
        })
      ),

    analyzeAgent: async (
      prompt: string,
      project_type?: string,
      api_key?: string,
      provider?: string,
      model_name?: string,
      base_url?: string
    ): Promise<AgentResponse> =>
      unwrap<AgentResponse>(
        await client.POST('/api/v1/agent/analyze', {
          body: { prompt, project_type, api_key, provider, model_name, base_url },
        })
      ),

    providerReliability: async (signal?: AbortSignal): Promise<SupplierReliability[]> => {
      const response = await fetch(`${BASE_URL}/api/v1/providers/reliability`, { signal });
      if (!response.ok) throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      return (await response.json()) as SupplierReliability[];
    },

    listWorkspaces: async (signal?: AbortSignal): Promise<WorkspaceSummary[]> => {
      const response = await fetch(`${BASE_URL}/api/v1/workspaces`, { signal });
      if (!response.ok) throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      return (await response.json()) as WorkspaceSummary[];
    },
  };

  const watchApi = {
    save: async (product: Product, query: string): Promise<{ id: number }> => {
      const header = watchHeader(true) ?? { 'X-Watch-Key': '' };
      return unwrap<{ id: number }>(
        await client.POST('/api/v1/watchlist/offers', {
          params: { header },
          body: { store: product.store.toLowerCase(), url: product.url, title: product.title, query },
        })
      );
    },

    offers: async (): Promise<WatchOffer[]> => {
      const header = watchHeader();
      if (!header) return [];
      return unwrap<WatchOffer[]>(await client.GET('/api/v1/watchlist/offers', { params: { header } }));
    },

    notifications: async (): Promise<WatchNotification[]> => {
      const header = watchHeader();
      if (!header) return [];
      return unwrap<WatchNotification[]>(
        await client.GET('/api/v1/watchlist/notifications', { params: { header } })
      );
    },

    history: async (id: number): Promise<WatchObservation[]> => {
      const header = watchHeader() ?? { 'X-Watch-Key': '' };
      return unwrap<WatchObservation[]>(
        await client.GET('/api/v1/watchlist/offers/{offer_id}/history', {
          params: { path: { offer_id: id }, header },
        })
      );
    },

    target: async (id: number, target_price: number | null): Promise<void> => {
      const header = watchHeader() ?? { 'X-Watch-Key': '' };
      return unwrap<void>(
        await client.PATCH('/api/v1/watchlist/offers/{offer_id}', {
          params: { path: { offer_id: id }, header },
          body: { target_price },
        })
      );
    },

    remove: async (id: number): Promise<void> => {
      const header = watchHeader() ?? { 'X-Watch-Key': '' };
      return unwrap<void>(
        await client.DELETE('/api/v1/watchlist/offers/{offer_id}', {
          params: { path: { offer_id: id }, header },
        })
      );
    },

    read: async (id: number): Promise<void> => {
      const header = watchHeader() ?? { 'X-Watch-Key': '' };
      return unwrap<void>(
        await client.POST('/api/v1/watchlist/notifications/{notification_id}/read', {
          params: { path: { notification_id: id }, header },
        })
      );
    },

    forecast: async (id: number, horizonDays = 30, signal?: AbortSignal): Promise<OfferForecast> => {
      const header = watchHeader() ?? { 'X-Watch-Key': '' };
      const response = await fetch(
        `${BASE_URL}/api/v1/watchlist/offers/${id}/forecast?horizon_days=${horizonDays}`,
        { headers: header, signal }
      );
      if (!response.ok) throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      return (await response.json()) as OfferForecast;
    },
  };

  return { client, api, watchApi };
}

const defaultServices = createApiServices();
export const api = defaultServices.api;
export const watchApi = defaultServices.watchApi;
