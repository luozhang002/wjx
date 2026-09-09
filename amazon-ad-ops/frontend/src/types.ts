export type SourceStatus = "ready" | "partial" | "not_configured";

export interface DashboardSummary {
  stores: number;
  products: number;
  keywords: number;
  pending_change_sets: number;
  active_observations: number;
}

export interface DataSourceStatus {
  key: string;
  label: string;
  status: SourceStatus;
  detail: string;
}

export interface ConnectorStatus {
  key: "lingxing_openapi" | "lingxing_mcp" | "sellersprite" | "codex";
  label: string;
  configured: boolean;
  reachable: boolean;
  status: SourceStatus;
  detail: string;
  action_label: string;
  checked_at: string | null;
  metadata: Record<string, string | number | boolean | null>;
  error: string | null;
}

export interface SellerSpriteCollection {
  accepted: boolean;
  requires_login: boolean;
  asin: string;
  run_id: string | null;
  message: string;
  ui_url: string;
}

export interface DashboardAlert {
  severity: "info" | "warning" | "critical";
  title: string;
  detail: string;
}

export interface Dashboard {
  summary: DashboardSummary;
  data_sources: DataSourceStatus[];
  alerts: DashboardAlert[];
}

export interface Store {
  id: string;
  name: string;
  marketplace: string;
  timezone: string;
  currency: string;
  created_at: string;
}

export interface Economics {
  price: string | null;
  landed_cost: string | null;
  amazon_fees: string | null;
  shipping_cost: string | null;
  refund_rate: string | null;
  target_margin: string | null;
  max_daily_ad_budget: string | null;
  max_promotion_loss: string | null;
  updated_at: string;
}

export interface Product {
  id: string;
  store_id: string;
  store_name: string;
  marketplace: string;
  asin: string;
  sku: string | null;
  title: string | null;
  lifecycle_stage: string;
  automation_level: string;
  economics: Economics | null;
  keyword_count: number;
  latest_import_at: string | null;
  created_at: string;
}

export interface ChangeSet {
  id: string;
  product_id: string;
  product_asin: string;
  status: string;
  risk_level: string;
  summary: string;
  strategy_stage: string;
  attribution_mature: boolean;
  created_at: string;
  actions: Array<{
    id: string;
    action_type: string;
    target_external_id: string;
  }>;
}

export interface SellerSpriteImport {
  id: string;
  source: string;
  row_count: number;
  captured_at: string | null;
  imported_at: string;
  duplicate: boolean;
}

export interface KeywordSnapshot {
  keyword: string;
  translation: string | null;
  observed_at: string | null;
  natural_rank: number | null;
  ad_rank: number | null;
  monthly_searches: number | null;
  monthly_purchases: number | null;
  purchase_rate_pct: string | null;
  traffic_share_pct: string | null;
  competing_products: number | null;
  ppc_low: string | null;
  ppc_mid: string | null;
  ppc_high: string | null;
}
