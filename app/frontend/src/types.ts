export interface Product {
  title: string;
  price: number;
  formatted_price?: string;
  currency?: string;
  package?: string;
  footprint?: string;
  specifications?: Record<string, number>;
  minimum_order_quantity?: number;
  order_multiple?: number;
  url: string;
  image_url?: string;
  store: string;
  in_stock: boolean;
  stock_status?: 'in_stock' | 'out_of_stock' | 'preorder' | 'unknown';
  stock_confirmed?: boolean;
  stock_quantity?: number | null;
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
  exact_mpn?: boolean;
  optional?: boolean;
}

export interface ShippingRule {
  flat_rate: number;
  free_shipping_min: number;
}

export interface OptimizeRequest {
  items: CartLine[];
  shipping_overrides: Record<string, ShippingRule>;
  budget?: number;
  max_nodes?: number;
  exchange_rates?: Record<string, string>;
  exchange_rate_date?: string;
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
    omitted_optional_line_indices?: number[];
    optimization_status?: "optimal" | "feasible" | "infeasible" | "limit_reached";
    explored_nodes?: number;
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


export interface WatchOffer {
  id: number;
  store: string;
  url: string;
  title: string;
  target_price: number | null;
  checked_at: number | null;
  observed_at: number | null;
  price: number | null;
  in_stock: boolean | null;
}

export interface WatchObservation {
  observed_at: number;
  price: number | null;
  in_stock: boolean | null;
}

export interface WatchNotification {
  id: number;
  offer_id: number;
  title: string;
  kind: 'target_price' | 'restock';
  price: number | null;
  observed_at: number;
  is_read: boolean;
}


export interface AlternativeComponent {
  mpn: string;
  manufacturer: string;
  logic: 'HC' | 'HCT';
  package: string;
  pinout: string[];
  min_supply_v: number;
  max_supply_v: number;
  datasheet_url: string;
}

export interface AlternativesResponse {
  status: 'matched' | 'unknown_part' | 'ambiguous_part' | 'voltage_outside_reference' | 'no_match';
  reference: AlternativeComponent | null;
  supply_v: number | null;
  uncertainties: ('board_supply' | 'logic_thresholds' | 'output_drive' | 'timing' | 'temperature' | 'footprint_tolerances')[];
  candidates: {
    component: AlternativeComponent;
    stock_status: 'in_stock' | 'unverified' | 'lookup_failed';
    offers: { store: string; title: string; url: string; price: number; stock_quantity: number | null }[];
  }[];
}

export interface ProviderHealth {
  provider: string;
  circuit: 'closed' | 'open' | 'half_open';
  successes: number;
  failures: number;
  skipped: number;
  success_rate: number | null;
  average_latency_ms: number | null;
  last_outcome: 'success' | 'failure' | 'skipped' | null;
  last_attempt_at: number | null;
  last_error_kind?: "network" | "timeout" | "rate_limit" | "forbidden" | "parsing" | "schema_drift" | "partial_response" | "unknown" | null;
  error_counts?: Record<string, number>;
}

export interface SupplierReliability {
  provider: string;
  score: number | null;
  grade: 'high' | 'medium' | 'low' | 'unknown';
  sample_count: number;
  success_rate: number | null;
  schema_stability: number | null;
  circuit: string;
  average_latency_ms: number | null;
  factors: Record<string, unknown>;
}

export interface OfferForecast {
  offer_id: string;
  sample_count: number;
  latest_price: number | null;
  projected_price: number | null;
  price_trend: 'rising' | 'falling' | 'stable' | 'insufficient_data';
  daily_price_change: number | null;
  volatility_pct: number | null;
  stockout_probability: number | null;
  horizon_days: number;
  confidence: 'high' | 'medium' | 'low' | 'none';
  advisory: string;
}

export interface WorkspaceSummary {
  id: string;
  name: string;
  owner_id: string;
  created_at: number;
}
