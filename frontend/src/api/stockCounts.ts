import type { StockCountStatus } from '@/utils/labels';

/** Sunucunun sayılan miktar için kabul ettiği üst sınır (StockCountLineBody.counted_qty) */
export const MAX_COUNTED_QTY = 1_000_000;

export interface StockCountLine {
  id: number;
  product: { id: number; sku: string; name: string };
  counted_qty: number;
  /** Açık sayımda ürünün güncel stoğu; tamamlanmış sayımda tamamlanma anındaki stok */
  system_qty: number;
  /** Onaylanmış, henüz kargolanmamış (Hazırlanıyor) siparişlerdeki miktar: stoktan düşülmüş ama hâlâ rafta */
  reserved_qty: number;
  /** Rafta beklenen miktar: system_qty + reserved_qty */
  expected_qty: number;
  /** Sayılan − beklenen */
  difference: number;
  counted_at: string;
  movement_id: number | null;
}

export interface StockCountListItem {
  id: number;
  status: StockCountStatus;
  note: string | null;
  created_by: { id: number; full_name: string };
  closed_by: { id: number; full_name: string } | null;
  created_at: string;
  completed_at: string | null;
  cancelled_at: string | null;
  line_count: number;
  difference_count: number;
}

export interface StockCountDetail extends StockCountListItem {
  lines: StockCountLine[];
}

export const stockCountKey = (id: number | string) => ['stock-counts', String(id)] as const;
