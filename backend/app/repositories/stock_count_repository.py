from collections.abc import Sequence

from sqlalchemy import Select, case, func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import (
    Order,
    OrderItem,
    OrderStatus,
    Product,
    RecordSource,
    StockCount,
    StockCountLine,
    StockCountStatus,
)


def reserved_query() -> Select:
    """Ürün başına, stoğu onayda düşülmüş ama henüz kargolanmamış (rafta duran) miktar.

    Olist'ten aktarılan siparişler stok hareketi yazmadığı için dahil edilmez.
    """
    return (
        select(OrderItem.product_id.label("product_id"), func.sum(OrderItem.quantity).label("reserved"))
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.status == OrderStatus.PREPARING, Order.source == RecordSource.APP)
        .group_by(OrderItem.product_id)
    )


class StockCountRepository:
    def __init__(self, db: Session):
        self.db = db

    def _with_lines(self):
        # Oturumda önceden yüklenmiş sayım ve ürünler de veritabanındaki güncel haliyle doldurulur.
        return (
            select(StockCount)
            .options(
                joinedload(StockCount.created_by),
                joinedload(StockCount.closed_by),
                selectinload(StockCount.lines).joinedload(StockCountLine.product),
            )
            .execution_options(populate_existing=True)
        )

    def get(self, count_id: int) -> StockCount | None:
        return self.db.scalar(self._with_lines().where(StockCount.id == count_id))

    def lock(self, count_id: int) -> StockCount | None:
        """Oturumu kilitler: satır girişi, tamamlama ve iptal aynı oturumda sırayla çalışır.

        Ürünler burada yüklenmez; tamamlamada stokları lock_products ile kilitlenerek okunur.
        """
        return self.db.scalar(
            select(StockCount)
            .options(selectinload(StockCount.lines))
            .where(StockCount.id == count_id)
            .with_for_update(of=StockCount)
            .execution_options(populate_existing=True)
        )

    def reserved_quantities(self, product_ids: Sequence[int]) -> dict[int, int]:
        if not product_ids:
            return {}
        query = reserved_query().where(OrderItem.product_id.in_(set(product_ids)))
        return {product_id: int(reserved) for product_id, reserved in self.db.execute(query).all()}

    def list(
        self, *, status: StockCountStatus | None, offset: int, limit: int
    ) -> tuple[list[tuple[StockCount, int, int]], int]:
        reserved = reserved_query().subquery()
        # Tamamlanmış satırda saklanan fark, taslakta güncel stok ve bekleyen siparişlere göre fark.
        live_difference = StockCountLine.counted_qty - Product.stock - func.coalesce(reserved.c.reserved, 0)
        line_difference = func.coalesce(StockCountLine.difference, live_difference)
        stats = (
            select(
                StockCountLine.count_id.label("count_id"),
                func.count(StockCountLine.id).label("line_count"),
                func.count(StockCountLine.id).filter(line_difference != 0).label("difference_count"),
            )
            .join(Product, Product.id == StockCountLine.product_id)
            .outerjoin(reserved, reserved.c.product_id == StockCountLine.product_id)
            .group_by(StockCountLine.count_id)
            .subquery()
        )
        query = select(StockCount)
        if status is not None:
            query = query.where(StockCount.status == status)
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        rows = self.db.execute(
            query.add_columns(func.coalesce(stats.c.line_count, 0), func.coalesce(stats.c.difference_count, 0))
            .outerjoin(stats, stats.c.count_id == StockCount.id)
            .options(joinedload(StockCount.created_by), joinedload(StockCount.closed_by))
            .order_by(case((StockCount.status == StockCountStatus.DRAFT, 0), else_=1), StockCount.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return [tuple(row) for row in rows], total
