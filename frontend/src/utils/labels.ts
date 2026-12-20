export type UserRole = 'admin' | 'warehouse' | 'customer';
export type OrderStatus = 'pending' | 'preparing' | 'shipped' | 'completed' | 'cancelled';
export type PaymentMethod = 'credit_card' | 'bank_transfer' | 'cash_on_delivery';
export type StockMovementType = 'in' | 'out' | 'order_out' | 'cancel_return' | 'count_in' | 'count_out' | 'purchase_in';
export type StockCountStatus = 'draft' | 'completed' | 'cancelled';
export type PurchaseOrderStatus = 'draft' | 'ordered' | 'partially_received' | 'received' | 'cancelled';
export type StockStatus = 'sufficient' | 'critical' | 'out_of_stock';
export type AuditEvent =
  | 'role_changed'
  | 'user_status_changed'
  | 'customer_status_changed'
  | 'product_price_changed'
  | 'order_cancelled'
  | 'order_shipment_updated'
  | 'stock_count_completed'
  | 'stock_count_cancelled'
  | 'supplier_created'
  | 'supplier_updated'
  | 'purchase_order_created'
  | 'purchase_order_updated'
  | 'purchase_order_sent'
  | 'purchase_order_received'
  | 'purchase_order_cancelled'
  | 'recommendations_generated'
  | 'recommendation_decided'
  | 'recommendations_cleaned'
  | 'login_failed'
  | 'login_throttled'
  | 'password_change_failed';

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
  purchase_in: 'Satın Alma Girişi',
};

/** Stoğu artıran hareket türleri (arka uçtaki stock_ledger.DECREASING'in tersi) */
export const incomingMovementTypes: ReadonlySet<StockMovementType> = new Set([
  'in',
  'cancel_return',
  'count_in',
  'purchase_in',
]);

export const stockCountStatusLabels: Record<StockCountStatus, string> = {
  draft: 'Açık',
  completed: 'Tamamlandı',
  cancelled: 'İptal',
};

export const purchaseOrderStatusLabels: Record<PurchaseOrderStatus, string> = {
  draft: 'Taslak',
  ordered: 'Sipariş Verildi',
  partially_received: 'Kısmen Teslim Alındı',
  received: 'Teslim Alındı',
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
  stock_count_cancelled: 'Stok Sayımı İptali',
  supplier_created: 'Tedarikçi Eklendi',
  supplier_updated: 'Tedarikçi Güncellendi',
  purchase_order_created: 'Satın Alma Taslağı',
  purchase_order_updated: 'Satın Alma Taslağı Düzenlendi',
  purchase_order_sent: 'Satın Alma Siparişi',
  purchase_order_received: 'Satın Alma Teslimi',
  purchase_order_cancelled: 'Satın Alma İptali',
  recommendations_generated: 'Öneri Üretimi',
  recommendation_decided: 'Öneri Kararı',
  recommendations_cleaned: 'Öneri Temizliği',
  login_failed: 'Başarısız Giriş',
  login_throttled: 'Engellenen Giriş',
  password_change_failed: 'Hatalı Şifre Değiştirme',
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

/** Stok önerisi durumları ve kararları (PBI-46) */
export const recommendationStatusLabels: Record<string, string> = {
  pending: 'Beklemede',
  approved: 'Onaylandı',
  adjusted: 'Düzeltildi',
  rejected: 'Reddedildi',
};

export const recommendationActionLabels: Record<string, string> = {
  approve: 'Onayla',
  adjust: 'Düzelt',
  reject: 'Reddet',
};

/** ERP Asistanı araçları ve onay gerektiren işlemleri (arka uçtaki assistant_service adları). */
export const assistantToolLabels: Record<string, string> = {
  stock_summary: 'Stok Özeti',
  critical_stock: 'Kritik Stok',
  stock_movements: 'Stok Hareketleri',
  forecasts: 'Talep Tahminleri',
  sales_report: 'Satış Raporu',
  generate_forecasts: 'Tahmin Üret',
  record_stock_movement: 'Stok Hareketi Kaydet',
  create_purchase_draft: 'Satın Alma Taslağı Oluştur',
};

export const assistantStatusLabels: Record<string, string> = {
  ok: 'Tamamlandı',
  confirmation_required: 'Onay Gerekli',
  confirmed: 'Onaylandı',
};

/**
 * Sütun başlıklarındaki terimlerin kısa açıklamaları.
 * Kritik stok kuralı utils/labels.ts getStockStatus ve arka uçtaki stock_repository ile aynıdır:
 * stok 0 ise Stokta Yok, 0 < stok < kritik eşik ise Kritik, stok kritik eşiğe eşit ya da büyükse Yeterli.
 */
export const termHints = {
  reportCategoryFilter: 'Yalnızca seçilen kategorinin satışlarını gösterir',
  sku: 'SKU: ürün kodu. Her ürünün kendine ait, tekrar etmeyen kodudur.',
  minStock:
    'Min. Stok: ürün kartında girilen en az stok miktarı. Normalde kritik eşik budur: stoğu bu miktarın altına inen ürün kritik stokta sayılır, stoğu 0 olan ürün Stokta Yok sayılır.',
  criticalThreshold:
    'Kritik eşik: bu miktarın altına inen ürün kritik stokta sayılır, stoğu 0 olan ürün Stokta Yok sayılır. Normalde ürünün Min. Stok değeridir; satış geçmişine göre hesaplanan eşik açıksa o değer kullanılır.',
  shortage: 'Eksik miktar: ürünün kritik eşiğe ulaşması için gereken adet (kritik eşik − mevcut stok).',
} as const;
