import type { CategoryRef, StockMovement } from './types';
import type { OrderStatus, PaymentMethod } from '@/utils/labels';

export type OrderAction = 'approve' | 'ship' | 'complete' | 'cancel';

export interface Shortage {
  product_id: number;
  sku: string;
  name: string;
  requested: number;
  available: number;
}

export interface OrderListItem {
  id: number;
  order_code: string;
  created_at: string;
  status: OrderStatus;
  customer: { id: number; full_name: string };
  item_count: number;
  total_amount: string;
  payment_method: PaymentMethod;
  source: 'app' | 'olist';
  /** Yalnızca Onay Bekliyor siparişte dolu: bütün kalemlerin stoğu yetiyorsa true */
  stock_sufficient: boolean | null;
  allowed_actions: OrderAction[];
}

export interface OrderPage {
  items: OrderListItem[];
  total: number;
  page: number;
  page_size: number;
  counts_by_status: Partial<Record<OrderStatus, number>>;
}

export interface OrderItem {
  id: number;
  product: { id: number; sku: string; name: string; image_url: string | null; stock: number; category: CategoryRef };
  quantity: number;
  unit_price: string;
  line_total: string;
}

export interface StatusHistory {
  from_status: OrderStatus | null;
  to_status: OrderStatus;
  changed_at: string;
  changed_by: { id: number; full_name: string } | null;
}

/** Tahmini teslim aralığı (YYYY-MM-DD) */
export interface DeliveryEstimate {
  earliest: string;
  latest: string;
}

export interface ShipmentInput {
  tracking_number: string;
  carrier: string | null;
}

/** Sık kullanılan kargo firmaları; listede olmayan firma da yazılabilir. */
export const CARRIERS = [
  'Yurtiçi Kargo',
  'Aras Kargo',
  'MNG Kargo',
  'PTT Kargo',
  'Sürat Kargo',
  'Hepsijet',
  'Trendyol Express',
  'UPS',
  'DHL',
];

/** Arka uçtaki doğrulamayla aynı: 5-40 karakter; harf, rakam ve tire. */
export const TRACKING_NUMBER_PATTERN = /^[A-Za-z0-9-]{5,40}$/;
export const TRACKING_NUMBER_MESSAGE = 'Takip numarası 5-40 karakter olmalı; yalnızca harf, rakam ve tire içerebilir.';
/** Kargoya Ver penceresinde takip numarası alanının altındaki biçim ipucu */
export const TRACKING_NUMBER_HINT = '5 ile 40 karakter arası, harf, rakam ve tire. Örnek: YK-123456789';
export const CARRIER_MAX_LENGTH = 40;

export interface OrderDetail extends OrderListItem {
  customer: {
    id: number;
    full_name: string;
    email: string;
    phone: string | null;
    company_name: string | null;
    address: string | null;
    city: string | null;
  };
  shipping_address: string | null;
  note: string | null;
  created_by: { id: number; full_name: string } | null;
  approved_at: string | null;
  shipped_at: string | null;
  completed_at: string | null;
  cancelled_at: string | null;
  tracking_number: string | null;
  carrier: string | null;
  /** Yalnızca Kargolandı durumunda dolu */
  estimated_delivery: DeliveryEstimate | null;
  items: OrderItem[];
  history: StatusHistory[];
  movements: (StockMovement & { product: { id: number; sku: string; name: string } })[];
  shortages: Shortage[];
}

export type { CustomerListItem } from './customers';

/** Eylem başarıyla yapıldığında gösterilen mesaj */
export const orderActionDoneMessages: Record<OrderAction, string> = {
  approve: 'Sipariş onaylandı, stok düşüldü.',
  ship: 'Sipariş kargoya verildi.',
  complete: 'Sipariş teslim edildi olarak işaretlendi.',
  cancel: 'Sipariş iptal edildi.',
};

export const orderActionLabels: Record<OrderAction, string> = {
  approve: 'Onayla',
  ship: 'Kargoya Ver',
  complete: 'Teslim Edildi',
  cancel: 'İptal Et',
};

/** Toplu depo işlemleri (PBI-56): toplama listesi ve toplu kargo en fazla bu kadar sipariş alır. */
export const MAX_BULK_ORDERS = 200;

export interface OrderRef {
  id: number;
  order_code: string;
}

export interface PickList {
  orders: (OrderRef & { customer: { id: number; full_name: string }; item_count: number })[];
  lines: {
    product_id: number;
    sku: string;
    name: string;
    quantity: number;
    orders: (OrderRef & { quantity: number })[];
  }[];
  total_quantity: number;
}

export interface BulkShipment extends ShipmentInput {
  order_id: number;
}

export interface BulkShipResult {
  shipped: OrderRef[];
}

/** Adresteki ?ids=1,2,3 değerini geçerli, tekrarsız sipariş kimliklerine çevirir. */
export function parseOrderIds(value: string | null): number[] {
  const ids = (value ?? '')
    .split(',')
    .map((part) => Number(part.trim()))
    .filter((id) => Number.isInteger(id) && id > 0);
  return [...new Set(ids)];
}
