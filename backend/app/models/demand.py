from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.catalog import Product
from app.models.user import Customer

OPEN_CONDITION = "notified_at IS NULL"


class DemandRequest(Base):
    """Stokta olmayan ürün için müşterinin bıraktığı talep ("Stoğa gelince haber ver", PBI-54).

    Stok yokken sipariş verilemediği için kaçırılan talep başka hiçbir yerde görünmez (sansürlü talep).
    Ürüne stok girip stok sıfırın üstüne çıktığında açık talepler bildirilmiş sayılır (notified_at);
    müşteri bildirimi kapattığında seen_at yazılır. Müşteri ve ürün başına tek açık talep olabilir.
    """

    __tablename__ = "demand_requests"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        Index(
            "uq_demand_requests_open_customer_product",
            "customer_id",
            "product_id",
            unique=True,
            postgresql_where=text(OPEN_CONDITION),
        ),
        Index("ix_demand_requests_open_product_id", "product_id", postgresql_where=text(OPEN_CONDITION)),
        Index("ix_demand_requests_customer_id_created_at", "customer_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    quantity: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    customer: Mapped[Customer] = relationship()
    product: Mapped[Product] = relationship()
