import type { CategoryRef, Page } from './types';
import type { DeliveryEstimate } from './orders';
import type { OrderStatus, PaymentMethod } from '@/utils/labels';
import { formatNumber } from '@/utils/format';
export type Availability = 'in_stock' | 'low_stock' | 'out_of_stock';
export type CatalogSort = 'recommended' | 'price_asc' | 'price_desc' | 'newest' | 'name';
export type StatusGroup = 'active' | 'completed' | 'cancelled';

export interface CatalogProduct {
  id: number;
  sku: string;
  name: string;
  description: string | null;
  category: CategoryRef;
  sale_price: string;
  image_url: string | null;
  availability: Availability;
  available_qty: number;
}

/** "Stoğa gelince haber ver" talebi; notified_at doluysa ürün stoğa girmiştir. */
export interface DemandRequest {
  id: number;
  product_id: number;
  quantity: number;
  created_at: string;
  notified_at: string | null;
}

export interface MyDemandRequest extends DemandRequest {
  product: CatalogProduct;
}

export interface CatalogProductDetail extends CatalogProduct {
  related: CatalogProduct[];
  /** Müşterinin bu ürün için açık talebi */
  demand_request: DemandRequest | null;
}

/** birlikte_alinan: ürün düzeyi birliktelik kuralı; kategori: veri yetmediğinde kategori eşleşmesi */
export type SuggestionReason = 'birlikte_alinan' | 'kategori';

/** "Bunu alanlar bunları da aldı" önerisi */
export interface AlsoBoughtProduct extends CatalogProduct {
  reason: SuggestionReason;
}

export interface CatalogPage extends Page<CatalogProduct> {
  min_price: string | null;
  max_price: string | null;
}

export interface CatalogCategory extends CategoryRef {
  product_count: number;
}

export type CartIssueType = 'not_available' | 'price_changed' | 'insufficient_stock';

export interface CartIssue {
  product_id: number;
  issue: CartIssueType;
  message: string;
  old_price: string | null;
  new_price: string | null;
  available_qty: number | null;
}

export interface CartValidation {
  products: CatalogProduct[];
  issues: CartIssue[];
}

export interface MyOrderItem {
  product_id: number;
  sku: string;
  name: string;
  image_url: string | null;
  category_name: string;
  quantity: number;
  unit_price: string;
  line_total: string;
}

export interface MyOrderSummary {
  id: number;
  order_code: string;
  created_at: string;
  status: OrderStatus;
  total_amount: string;
  item_count: number;
  preview: MyOrderItem[];
  can_cancel: boolean;
}

export interface MyOrderDetail extends MyOrderSummary {
  items: MyOrderItem[];
  payment_method: PaymentMethod;
  shipping_address: string | null;
  note: string | null;
  timeline: { status: OrderStatus; at: string }[];
  tracking_number: string | null;
  carrier: string | null;
  estimated_delivery: DeliveryEstimate | null;
}

export const availabilityText = (product: Pick<CatalogProduct, 'availability' | 'available_qty'>) =>
  product.availability === 'out_of_stock'
    ? 'Stokta Yok'
    : product.availability === 'low_stock'
      ? `Son ${formatNumber(product.available_qty)} ürün`
      : 'Stokta';

// Beyaz kart zemininde metin olarak AA kontrastında.
export const availabilityColor: Record<Availability, string> = {
  in_stock: '#047857',
  low_stock: '#B45309',
  out_of_stock: '#64748B',
};

// Koyu kart zemininde (#23272C) metin olarak AA kontrastında.
export const darkAvailabilityColor: Record<Availability, string> = {
  in_stock: '#6EE7B7',
  low_stock: '#FCD34D',
  out_of_stock: '#A0A7B0',
};
