export interface Product {
  title: string;
  price: number;
  formatted_price?: string;
  url: string;
  image_url?: string;
  store: string;
  in_stock: boolean;
  sku?: string;
  mpn?: string;
  manufacturer?: string;
  lead_time?: string;
}

export interface SearchResponse {
  success: boolean;
  query: string;
  count: number;
  products: Product[];
  message?: string;
  error?: string;
  latency_ms?: number;
}

export interface BatchSearchResponse {
  success: boolean;
  count: number;
  results: Record<string, Product[]>;
  message?: string;
}

export interface ProviderInfo {
  name: string;
  display_name: string;
  base_url: string;
  status: string;
}

export interface ProviderListResponse {
  success: boolean;
  count: number;
  providers: ProviderInfo[];
}

export interface CartLine {
  query: string;
  quantity: number;
}

export interface ShippingRule {
  flat_rate: number;
  free_shipping_min: number;
}

export interface OptimizeRequest {
  items: CartLine[];
  shipping_overrides: Record<string, ShippingRule>;
}

interface CartProduct {
  name: string;
  price: number;
  url: string;
  stock_quantity: number | null;
}

interface CartItem extends CartLine {
  line_index: number;
  price: number;
  product: CartProduct | null;
}

export interface CartStoreGroup {
  store: string;
  items: CartItem[];
  subtotal: number;
  shipping: number;
  total: number;
}

interface CartStoreSummary {
  store: string;
  items: CartItem[];
  total_price: number;
  shipping_cost: number;
  total_with_shipping: number;
}

export interface OptimizationResponse {
  success: boolean;
  message: string;
  total_cost: number | null;
  recommended: 'single_store' | 'split' | null;
  details: {
    queries: string[];
    store_summaries: CartStoreSummary[];
    cheapest_store: CartStoreSummary | null;
    best_split: { groups: CartStoreGroup[]; grand_total: number } | null;
    unassigned_line_indices: number[];
  };
}

export interface AgentLogEntry {
  timestamp: string;
  level: 'INFO' | 'WARN' | 'EXEC' | 'SUCCESS' | 'ERROR';
  message: string;
}

export interface AgentResponse {
  success: boolean;
  message: string;
  data?: Record<string, any>;
  logs?: AgentLogEntry[];
  error?: string;
}
