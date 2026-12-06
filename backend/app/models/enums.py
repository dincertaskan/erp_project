import enum

from sqlalchemy import Enum


class UserRole(enum.StrEnum):
    ADMIN = "admin"
    WAREHOUSE = "warehouse"
    CUSTOMER = "customer"


class OrderStatus(enum.StrEnum):
    PENDING = "pending"  # Onay Bekliyor
    PREPARING = "preparing"  # Hazırlanıyor
    SHIPPED = "shipped"  # Kargolandı
    COMPLETED = "completed"  # Tamamlandı
    CANCELLED = "cancelled"  # İptal


class PaymentMethod(enum.StrEnum):
    CREDIT_CARD = "credit_card"  # Kredi Kartı
    BANK_TRANSFER = "bank_transfer"  # Havale/EFT
    CASH_ON_DELIVERY = "cash_on_delivery"  # Kapıda Ödeme


class StockMovementType(enum.StrEnum):
    IN = "in"  # Elle stok girişi
    OUT = "out"  # Elle stok çıkışı
    ORDER_OUT = "order_out"  # Sipariş onayında otomatik çıkış
    CANCEL_RETURN = "cancel_return"  # Hazırlanıyor durumundaki siparişin iptalinde iade
    COUNT_IN = "count_in"  # Sayım düzeltmesi: sayılan stok sistemdekinden fazla
    COUNT_OUT = "count_out"  # Sayım düzeltmesi: sayılan stok sistemdekinden az
    PURCHASE_IN = "purchase_in"  # Satın alma siparişinin teslim alınması


class StockCountStatus(enum.StrEnum):
    DRAFT = "draft"  # Sayılıyor
    COMPLETED = "completed"  # Tamamlandı, farklar stoğa yazıldı
    CANCELLED = "cancelled"  # İptal, stoğa dokunulmadı


class PurchaseOrderStatus(enum.StrEnum):
    DRAFT = "draft"  # Taslak
    ORDERED = "ordered"  # Sipariş verildi (tedarikçiye gönderildi)
    PARTIALLY_RECEIVED = "partially_received"  # Kısmen teslim alındı
    RECEIVED = "received"  # Teslim alındı
    CANCELLED = "cancelled"  # İptal


# Teslim beklenen (stoğa girmesi gereken miktarı kalan) satın alma siparişleri
OPEN_PURCHASE_ORDER_STATUSES = (PurchaseOrderStatus.ORDERED, PurchaseOrderStatus.PARTIALLY_RECEIVED)


class NotificationType(enum.StrEnum):
    CRITICAL_STOCK = "critical_stock"  # Ürün kritik eşiğin altına indi
    RECOMMENDATION_PENDING = "recommendation_pending"  # Onay bekleyen stok önerisi (PBI-46)
    PURCHASE_ORDER_LATE = "purchase_order_late"  # Beklenen teslim tarihi geçen satın alma siparişi


class RecordSource(enum.StrEnum):
    APP = "app"
    OLIST = "olist"


def pg_enum(enum_cls: type[enum.Enum], name: str) -> Enum:
    """Veritabanında enum'un adını değil değerini saklayan PostgreSQL enum tipi."""
    return Enum(enum_cls, name=name, values_callable=lambda e: [m.value for m in e], validate_strings=True)
