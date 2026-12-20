import { useQuery } from '@tanstack/react-query';
import type { PurchaseOrderStatus } from '@/utils/labels';
import { api } from './client';
import { queryKeys } from './queryKeys';
import type { Page } from './types';

export interface SupplierRef {
  id: number;
  name: string;
}

export interface Supplier extends SupplierRef {
  contact_name: string | null;
  phone: string | null;
  email: string | null;
  address: string | null;
  note: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  /** Varsayılan tedarikçisi bu olan aktif ürün sayısı */
  product_count: number;
}

export interface PurchaseOrderLine {
  id: number;
  product: { id: number; sku: string; name: string };
  quantity: number;
  unit_cost: string;
  line_total: string;
  received_qty: number;
  remaining_qty: number;
}

export interface PurchaseOrderHistoryEntry {
  from_status: PurchaseOrderStatus | null;
  to_status: PurchaseOrderStatus;
  changed_by: { id: number; full_name: string } | null;
  changed_at: string;
}

export interface PurchaseOrderListItem {
  id: number;
  code: string;
  status: PurchaseOrderStatus;
  supplier: SupplierRef;
  /** Sipariş gönderildiği gün (YYYY-MM-DD); taslakta null */
  order_date: string | null;
  /** Beklenen teslim günü; taslakta boşsa gönderilirken sipariş günü + tedarik süresi olur */
  expected_date: string | null;
  /** Teslim bekleniyor ve beklenen tarih geçti */
  is_late: boolean;
  line_count: number;
  total_cost: string;
  created_at: string;
}

export interface PurchaseOrderDetail extends PurchaseOrderListItem {
  note: string | null;
  created_by: { id: number; full_name: string } | null;
  sent_at: string | null;
  received_at: string | null;
  cancelled_at: string | null;
  lines: PurchaseOrderLine[];
  history: PurchaseOrderHistoryEntry[];
}

export interface DraftsResult {
  orders: PurchaseOrderDetail[];
  /** Varsayılan (aktif) tedarikçisi olmadığı için taslağa eklenmeyen ürünler */
  skipped: { id: number; sku: string; name: string }[];
}

/** Teslim beklenen durumlar (arka uçtaki OPEN_PURCHASE_ORDER_STATUSES) */
export const openPurchaseOrderStatuses: ReadonlySet<PurchaseOrderStatus> = new Set(['ordered', 'partially_received']);

/**
 * Ürünün teslim beklenen satın alma siparişleri, en eskisi önce. Stok girişi penceresi tedarikçiden gelen malın
 * sipariş üzerinden teslim alınmasını önermek için kullanır.
 */
export function useOpenPurchaseOrdersForProduct(productId: number) {
  return useQuery({
    queryKey: queryKeys.purchaseOrders.openForProduct(productId),
    queryFn: async () => {
      const { data } = await api.get<Page<PurchaseOrderListItem>>('/purchase-orders', {
        params: { product_id: productId, status: [...openPurchaseOrderStatuses], page_size: 100 },
        paramsSerializer: { indexes: null },
      });
      // Liste en yeni önce gelir; en eski bekleyen sipariş öne alınır.
      return { orders: [...data.items].reverse(), total: data.total };
    },
    staleTime: 30 * 1000,
  });
}

/** Ürün formu ve sipariş formu için aktif tedarikçiler (az sayıda olduğu varsayılır) */
export function useActiveSuppliers(enabled = true) {
  return useQuery({
    queryKey: queryKeys.suppliers.active(),
    queryFn: async () =>
      (await api.get<Page<Supplier>>('/suppliers', { params: { is_active: true, page_size: 100 } })).data.items,
    enabled,
    staleTime: 60 * 1000,
  });
}

/** Ürünlerin listesinden varsayılan tedarikçiye göre gruplanmış taslaklar (kritik stok, öneri ekranı) */
export async function createDrafts(items: { product_id: number; quantity: number }[], note?: string) {
  return (await api.post<DraftsResult>('/purchase-orders/drafts', { items, note: note ?? null })).data;
}
