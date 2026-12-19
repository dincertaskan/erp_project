import { api } from './client';
export interface ForecastBandPoint {
  forecast_week: string;
  q10: number;
  q50: number;
  q90: number;
  model_name: string;
}
export interface ForecastFeatureContribution {
  feature: string;
  label: string;
  contribution: number;
  direction: 'up' | 'down' | 'neutral' | string;
}
export interface StockRecommendationItem {
  id: number;
  product_id: number;
  product_name: string;
  product_sku: string;
  image_url: string | null;
  category_id: number | null;
  category_name: string | null;
  forecast_week: string;
  recommended_quantity: number;
  adjusted_quantity: number | null;
  final_quantity: number;
  reason: string;
  status: string;
  decision_note: string | null;
  decided_at: string | null;
  created_at: string;
  forecast_band: ForecastBandPoint[];
  top_features?: ForecastFeatureContribution[];
}
export interface AcceptanceMetrics {
  total_decided: number;
  approved_count: number;
  adjusted_count: number;
  rejected_count: number;
  accepted_count: number;
  acceptance_rate: number;
}
export interface RecommendationsListResponse {
  items: StockRecommendationItem[];
  metrics: AcceptanceMetrics;
}
/**
 * Üretim yalnızca stoğu kritik eşiğin altındaki ürünlere öneri yazar. Bekleyen önerisi olan, açık satın alma
 * siparişinde (taslak, sipariş verildi, kısmen teslim alındı) bulunan ya da önerisi son 7 günde reddedilen ürün
 * atlanır; her ürün tek sebeple sayılır ve skipped bunların toplamıdır.
 */
export interface GenerateResponse {
  created: number;
  skipped: number;
  skipped_pending: number;
  skipped_open_order: number;
  skipped_recently_rejected: number;
}
export interface DecisionResponse {
  recommendation: StockRecommendationItem;
  drafts_created: number;
  draft_codes: string[];
  skipped: Array<Record<string, unknown>>;
  metrics: AcceptanceMetrics;
}
export const recommendationsApi = {
  list: (params?: { status?: string; category_id?: number }) =>
    api.get<RecommendationsListResponse>('/stock/recommendations', { params }).then((x) => x.data),
  generate: (payload?: Record<string, unknown>) =>
    api.post<GenerateResponse>('/stock/recommendations/generate', payload ?? {}).then((x) => x.data),
  decide: (id: number, payload: { action: 'approve' | 'adjust' | 'reject'; quantity?: number; note?: string }) =>
    api.post<DecisionResponse>(`/stock/recommendations/${id}/decide`, payload).then((x) => x.data),
};
