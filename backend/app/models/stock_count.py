from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.catalog import Product
from app.models.enums import StockCountStatus, pg_enum
from app.models.inventory import StockMovement
from app.models.user import User


class StockCount(Base):
    """Rafta sayılan stokla sistemdeki stoğun karşılaştırıldığı sayım oturumu (PBI-58).

    Taslak oturuma ürün başına sayılan miktar girilir. Tamamlanınca her satırın o anki sistem stoğu ve farkı
    satıra yazılır; fark "Sayım düzeltmesi" hareketiyle stoğa işlenir. Tamamlanan ya da iptal edilen oturum
    değiştirilemez.
    """

    __tablename__ = "stock_counts"
    __table_args__ = (Index("ix_stock_counts_created_at", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[StockCountStatus] = mapped_column(
        pg_enum(StockCountStatus, "stock_count_status"), default=StockCountStatus.DRAFT
    )
    note: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    closed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_by: Mapped[User] = relationship(foreign_keys=[created_by_id])
    closed_by: Mapped[User | None] = relationship(foreign_keys=[closed_by_id])
    lines: Mapped[list["StockCountLine"]] = relationship(
        back_populates="count", cascade="all, delete-orphan", order_by="StockCountLine.id"
    )


class StockCountLine(Base):
    """Sayımdaki bir ürün. system_qty, reserved_qty ve difference sayım tamamlanınca yazılır; taslakta boştur.

    Stok sipariş onayında düşülür ama ürün raftan kargoda çıkar: Hazırlanıyor durumundaki siparişlerin ürünleri
    hâlâ raftadır (reserved_qty). Rafta beklenen miktar system_qty + reserved_qty, fark sayılan − beklenendir.

    Farklar sonradan sorgulanabilsin diye saklanır (ör. anomali tespiti, PBI-50); stoğa işlenen hareket
    movement_id ile bağlıdır (fark sıfırsa hareket yoktur).
    """

    __tablename__ = "stock_count_lines"
    __table_args__ = (
        UniqueConstraint("count_id", "product_id"),
        CheckConstraint("counted_qty >= 0", name="counted_qty_non_negative"),
        Index("ix_stock_count_lines_product_id", "product_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    count_id: Mapped[int] = mapped_column(ForeignKey("stock_counts.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"))
    counted_qty: Mapped[int] = mapped_column(Integer)
    system_qty: Mapped[int | None] = mapped_column(Integer)
    reserved_qty: Mapped[int | None] = mapped_column(Integer)
    difference: Mapped[int | None] = mapped_column(Integer)
    movement_id: Mapped[int | None] = mapped_column(ForeignKey("stock_movements.id", ondelete="RESTRICT"))
    counted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    count: Mapped[StockCount] = relationship(back_populates="lines")
    product: Mapped[Product] = relationship()
    movement: Mapped[StockMovement | None] = relationship()
