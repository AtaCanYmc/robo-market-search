import type { Product, ProviderInfo, ShippingRule } from '../types';

const builtins = [
  ['robotistan', 'Robotistan', 'https://www.robotistan.com', 'bg-rose-500'],
  ['robolink', 'Robolink', 'https://www.robolinkmarket.com', 'bg-sky-500'],
  ['robo90', 'Robo90', 'https://www.robo90.com', 'bg-teal-500'],
  ['direncnet', 'Direnç.net', 'https://www.direnc.net', 'bg-orange-500'],
  ['ozdisan', 'Özdisan', 'https://www.ozdisan.com', 'bg-blue-600'],
  ['motorobit', 'Motorobit', 'https://www.motorobit.com', 'bg-amber-500'],
];

export interface StoreView extends ProviderInfo {
  id: string;
  dotColor: string;
}

export function storeViews(providers: ProviderInfo[]): StoreView[] {
  return providers.map(provider => ({
    ...provider,
    id: provider.name.toLowerCase(),
    display_name: provider.display_name || provider.name,
    dotColor: builtins.find(([id]) => id === provider.name.toLowerCase())?.[3] ?? 'bg-slate-500',
  }));
}

// Presentation fallback while the API is unavailable; never used as a registry.
export const fallbackStores = storeViews(builtins.map(([name, display_name, base_url]) => ({
  name, display_name, base_url, status: 'unknown',
})));

export function providerLabel(stores: StoreView[], id: string): string {
  return stores.find(store => store.id === id.toLowerCase())?.display_name ?? id;
}

export function productImageSource(product: Product, stores: StoreView[]): string | null {
  if (!product.image_url?.trim()) return null;
  try {
    const base = stores.find(store => store.id === product.store.toLowerCase())?.base_url || product.url;
    const url = new URL(product.image_url.trim(), base);
    if (!['http:', 'https:'].includes(url.protocol)) return null;
    url.protocol = 'https:';
    return url.href;
  } catch {
    return null;
  }
}

export function readShippingOverrides(saved: string | null, legacy: string | null): Record<string, ShippingRule> {
  try {
    const values = JSON.parse(saved ?? legacy ?? '{}');
    if (!values || typeof values !== 'object' || Array.isArray(values)) return {};
    const entries = Object.entries(values).flatMap(([id, value]) => {
      if (!/^[a-z0-9][a-z0-9_-]*$/.test(id)) return [];
      const rule = value as Partial<ShippingRule> | null;
      const rate = saved === null ? values.shippingFee : rule?.flat_rate;
      const minimum = saved === null ? value : rule?.free_shipping_min;
      return typeof rate === 'number' && typeof minimum === 'number' &&
        Number.isFinite(rate) && Number.isFinite(minimum) && rate >= 0 && minimum >= 0
        ? [[id, { flat_rate: rate, free_shipping_min: minimum }]] : [];
    });
    return Object.fromEntries(entries);
  } catch {
    return {};
  }
}

export function activeShippingOverrides(overrides: Record<string, ShippingRule>, defaults: Record<string, ShippingRule> | null): Record<string, ShippingRule> {
  return Object.fromEntries(Object.entries(overrides).filter(([id]) => defaults && Object.prototype.hasOwnProperty.call(defaults, id)));
}
