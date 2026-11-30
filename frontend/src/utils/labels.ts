export type UserRole = 'admin' | 'warehouse' | 'customer';
export type OrderStatus = 'pending' | 'preparing' | 'shipped' | 'completed' | 'cancelled';
export type PaymentMethod = 'credit_card' | 'bank_transfer' | 'cash_on_delivery';
export type StockMovementType = 'in' | 'out' | 'order_out' | 'cancel_return' | 'count_in' | 'count_out';
export type StockCountStatus = 'draft' | 'completed' | 'cancelled';
export type StockStatus = 'sufficient' | 'critical' | 'out_of_stock';
export type AuditEvent =
  | 'role_changed'
  | 'user_status_changed'
  | 'customer_status_changed'
  | 'product_price_changed'
  | 'order_cancelled'
  | 'order_shipment_updated'
  | 'stock_count_completed'
  | 'login_failed'
  | 'login_throttled';

export const roleLabels: Record<UserRole, string> = {
  admin: 'Yönetici',
  warehouse: 'Depo Personeli',
  customer: 'Müşteri',
};

export const orderStatusLabels: Record<OrderStatus, string> = {
  pending: 'Onay Bekliyor',
  preparing: 'Hazırlanıyor',
  shipped: 'Kargolandı',
  completed: 'Tamamlandı',
  cancelled: 'İptal',
};

export const paymentMethodLabels: Record<PaymentMethod, string> = {
  credit_card: 'Kredi Kartı',
  bank_transfer: 'Havale/EFT',
  cash_on_delivery: 'Kapıda Ödeme',
};

export const movementTypeLabels: Record<StockMovementType, string> = {
  in: 'Giriş',
  out: 'Çıkış',
  order_out: 'Sipariş Çıkışı',
  cancel_return: 'İptal İadesi',
  count_in: 'Sayım Fazlası',
  count_out: 'Sayım Eksiği',
};

/** Stoğu artıran hareket türleri (arka uçtaki stock_ledger.DECREASING'in tersi) */
export const incomingMovementTypes: ReadonlySet<StockMovementType> = new Set(['in', 'cancel_return', 'count_in']);

export const stockCountStatusLabels: Record<StockCountStatus, string> = {
  draft: 'Açık',
  completed: 'Tamamlandı',
  cancelled: 'İptal',
};

export const auditEventLabels: Record<AuditEvent, string> = {
  role_changed: 'Rol Değişikliği',
  user_status_changed: 'Kullanıcı Durumu',
  customer_status_changed: 'Müşteri Durumu',
  product_price_changed: 'Fiyat Değişikliği',
  order_cancelled: 'Sipariş İptali',
  order_shipment_updated: 'Kargo Bilgisi',
  stock_count_completed: 'Stok Sayımı',
  login_failed: 'Başarısız Giriş',
  login_throttled: 'Engellenen Giriş',
};

export const stockStatusLabels: Record<StockStatus, string> = {
  sufficient: 'Yeterli',
  critical: 'Kritik',
  out_of_stock: 'Stokta Yok',
};

/** Arka uçtaki stock_repository tanımlarıyla aynı: stok 0 ise tükendi, 0 < stok < eşik (critical_threshold) ise kritik. */
export function getStockStatus(stock: number, threshold: number): StockStatus {
  if (stock <= 0) return 'out_of_stock';
  if (stock < threshold) return 'critical';
  return 'sufficient';
}
