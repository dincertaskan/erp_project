from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin
from app.models.catalog import Product
from app.models.enums import PurchaseOrderStatus, pg_enum
from app.models.user import User


class Supplier(TimestampMixin, Base):
    """Ürünlerin satın alındığı tedarikçi (PBI-48). Silinmez, pasife alınır."""

    __tablename__ = "suppliers"
    __table_args__ = (Index("uq_suppliers_name_lower", text("lower(name)"), unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    contact_name: Mapped[str | None] = mapped_column(String(100))
    phone: Mapped[str | None] = mapped_column(String(30))
    email: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(Text)
    note: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")


class PurchaseOrderCodeCounter(Base):
    """Satın alma siparişi kodundaki yıl bazlı sıra (SAT-2026-000001); order_code_counters ile aynı yöntem."""

    __tablename__ = "purchase_order_code_counters"
    __table_args__ = (CheckConstraint("last_value > 0", name="last_value_positive"),)

    year: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    last_value: Mapped[int] = mapped_column(Integer)


class PurchaseOrder(TimestampMixin, Base):
    """Tedarikçiye verilen satın alma siparişi: taslak → sipariş verildi → (kısmen) teslim alındı ya da iptal.

    order_date sipariş gönderildiği gün (İstanbul), expected_date beklenen teslim günüdür. Teslim alınan
    miktarlar satırlarda tutulur; stoğa "purchase_in" hareketiyle, purchase_order_id bağlantısıyla işlenir.
    """

    __tablename__ = "purchase_orders"
    __table_args__ = (
        Index("ix_purchase_orders_supplier_id", "supplier_id"),
        Index("ix_purchase_orders_status_expected_date", "status", "expected_date"),
        Index("ix_purchase_orders_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id", ondelete="RESTRICT"))
    status: Mapped[PurchaseOrderStatus] = mapped_column(
        pg_enum(PurchaseOrderStatus, "purchase_order_status"),
        default=PurchaseOrderStatus.DRAFT,
        server_default=PurchaseOrderStatus.DRAFT.value,
    )
    order_date: Mapped[date | None] = mapped_column(Date)
    expected_date: Mapped[date | None] = mapped_column(Date)
    note: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    supplier: Mapped[Supplier] = relationship()
    created_by: Mapped[User | None] = relationship()
    lines: Mapped[list["PurchaseOrderLine"]] = relationship(
        back_populates="purchase_order", cascade="all, delete-orphan", order_by="PurchaseOrderLine.id"
    )
    history: Mapped[list["PurchaseOrderStatusHistory"]] = relationship(
        back_populates="purchase_order", cascade="all, delete-orphan", order_by="PurchaseOrderStatusHistory.id"
    )


class PurchaseOrderLine(Base):
    __tablename__ = "purchase_order_lines"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_cost >= 0", name="unit_cost_non_negative"),
        CheckConstraint("received_qty >= 0 AND received_qty <= quantity", name="received_qty_in_range"),
        UniqueConstraint("purchase_order_id", "product_id", name="uq_purchase_order_lines_order_product"),
        Index("ix_purchase_order_lines_product_id", "product_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_order_id: Mapped[int] = mapped_column(ForeignKey("purchase_orders.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    received_qty: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    purchase_order: Mapped[PurchaseOrder] = relationship(back_populates="lines")
    product: Mapped[Product] = relationship()


class PurchaseOrderStatusHistory(Base):
    """Durum geçişleri ve teslim alımlar: kim, ne zaman. Kısmi teslimde aynı durum tekrar yazılabilir."""

    __tablename__ = "purchase_order_status_history"
    __table_args__ = (Index("ix_purchase_order_status_history_purchase_order_id", "purchase_order_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_order_id: Mapped[int] = mapped_column(ForeignKey("purchase_orders.id", ondelete="CASCADE"))
    from_status: Mapped[PurchaseOrderStatus | None] = mapped_column(
        pg_enum(PurchaseOrderStatus, "purchase_order_status")
    )
    to_status: Mapped[PurchaseOrderStatus] = mapped_column(pg_enum(PurchaseOrderStatus, "purchase_order_status"))
    changed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    purchase_order: Mapped[PurchaseOrder] = relationship(back_populates="history")
    changed_by: Mapped[User | None] = relationship()
