from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import ColumnElement, Float, Row, and_, cast, func, select, union_all
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models import Order, Product, StockMovement, StockMovementType
from app.repositories.search import contains_pattern
from app.schemas.stock import MovementFilters

# Stok durumu tanımlarının tek kaynağı. Dashboard sayacı, menü rozeti, kritik stok sayfası ve ürün
# listesindeki stok filtresi bunları kullanır; ekrandaki etiketi üreten schemas.catalog.stock_status
# aynı kuralı Python'da uygular (testle eşitliği sınanır).
#   Tükendi: stok = 0
#   Kritik:  0 < stok < eşik
#   Yeterli: stok > 0 ve stok >= eşik
# Eşik normalde elle girilen min_stock'tur. DYNAMIC_REORDER_POINT açıkken satış geçmişinden hesaplanan
# reorder_point kullanılır; hesaplanmamış üründe min_stock'a düşülür (PBI-47). Ayar çalışma anında
# okunur, bu yüzden tanımlar sabit değil fonksiyondur.


def critical_threshold() -> ColumnElement[int]:
    if settings.DYNAMIC_REORDER_POINT:
        return func.coalesce(Product.reorder_point, Product.min_stock)
    return Product.min_stock


def out_of_stock() -> ColumnElement[bool]:
    return Product.stock <= 0


def critical() -> ColumnElement[bool]:
    return and_(Product.stock > 0, Product.stock < critical_threshold())


def sufficient() -> ColumnElement[bool]:
    return and_(Product.stock > 0, Product.stock >= critical_threshold())


class StockRepository:
    def __init__(self, db: Session):
        self.db = db

    def movements(self, filters: MovementFilters, *, offset: int, limit: int) -> tuple[list[StockMovement], int]:
        query = select(StockMovement)
        if filters.date_from is not None:
            query = query.where(StockMovement.created_at >= filters.date_from)
        if filters.date_to is not None:
            query = query.where(StockMovement.created_at <= filters.date_to)
        if filters.product_id is not None:
            query = query.where(StockMovement.product_id == filters.product_id)
        if filters.types:
            query = query.where(StockMovement.movement_type.in_(filters.types))
        if filters.user_id is not None:
            query = query.where(StockMovement.user_id == filters.user_id)
        if filters.order_code:
            query = query.join(Order, Order.id == StockMovement.order_id).where(
                Order.order_code.ilike(contains_pattern(filters.order_code))
            )
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        items = self.db.scalars(
            query.options(
                joinedload(StockMovement.product), joinedload(StockMovement.user), joinedload(StockMovement.order)
            )
            .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return list(items), total

    def critical(self, *, category_ids: Sequence[int], offset: int, limit: int) -> tuple[list[Product], int]:
        query = select(Product).where(Product.is_active.is_(True), critical())
        if category_ids:
            query = query.where(Product.category_id.in_(category_ids))
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        # En kritik önce: stok / eşik oranı küçük olan üstte (eşik > stock > 0 olduğundan sıfıra bölünmez).
        ratio = cast(Product.stock, Float) / critical_threshold()
        products = self.db.scalars(
            query.options(joinedload(Product.category), joinedload(Product.supplier))
            .order_by(ratio, Product.name)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(products), total

    def out_of_stock_products(
        self, *, category_ids: Sequence[int], offset: int, limit: int
    ) -> tuple[list[Product], int]:
        """Stoğu tükenmiş aktif ürünler; kritik eşiği 0 olanlar da dahil. Kritik stok sayısına girmezler."""
        query = select(Product).where(Product.is_active.is_(True), out_of_stock())
        if category_ids:
            query = query.where(Product.category_id.in_(category_ids))
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        # Eşiği yüksek olan (en çok ihtiyaç duyulan) önce.
        products = self.db.scalars(
            query.options(joinedload(Product.category), joinedload(Product.supplier))
            .order_by(critical_threshold().desc(), Product.name, Product.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(products), total

    def critical_count(self) -> int:
        return self.db.scalar(select(func.count()).where(Product.is_active.is_(True), critical()))

    def active_product_count(self) -> int:
        return self.db.scalar(select(func.count()).where(Product.is_active.is_(True)))

    def movement_count_since(self, since: datetime) -> int:
        return self.db.scalar(select(func.count()).where(StockMovement.created_at >= since))

    def sold_since(self, product_ids: Sequence[int], since: datetime) -> dict[int, int]:
        if not product_ids:
            return {}
        rows = self.db.execute(
            select(StockMovement.product_id, func.sum(StockMovement.quantity))
            .where(
                StockMovement.product_id.in_(product_ids),
                StockMovement.movement_type == StockMovementType.ORDER_OUT,
                StockMovement.created_at >= since,
            )
            .group_by(StockMovement.product_id)
        ).all()
        return {product_id: int(total) for product_id, total in rows}

    def last_movement_at(self, product_ids: Sequence[int]) -> dict[int, datetime]:
        if not product_ids:
            return {}
        rows = self.db.execute(
            select(StockMovement.product_id, func.max(StockMovement.created_at))
            .where(StockMovement.product_id.in_(product_ids))
            .group_by(StockMovement.product_id)
        ).all()
        return dict(rows)

    def outgoing_samples(
        self,
        types: Sequence[StockMovementType],
        *,
        date_from: datetime,
        date_to: datetime,
        history_per_product: int,
        product_id: int | None = None,
    ) -> list[Row]:
        """Aralıktaki çıkışlar ve her ürünün aralıktan önceki son history_per_product çıkışı (taban çizgisi).

        Yalnızca skorlamaya gereken sütunlar döner; ürün ve kullanıcı yüklenmez.
        """
        columns = (
            StockMovement.id,
            StockMovement.product_id,
            StockMovement.movement_type,
            StockMovement.quantity,
            StockMovement.previous_stock,
            StockMovement.created_at,
        )
        outgoing = StockMovement.movement_type.in_(types)
        if product_id is not None:
            outgoing = and_(outgoing, StockMovement.product_id == product_id)
        in_range = select(*columns).where(
            outgoing, StockMovement.created_at >= date_from, StockMovement.created_at <= date_to
        )
        rank = (
            func.row_number()
            .over(
                partition_by=StockMovement.product_id,
                order_by=(StockMovement.created_at.desc(), StockMovement.id.desc()),
            )
            .label("rank")
        )
        ranked = select(*columns, rank).where(outgoing, StockMovement.created_at < date_from).subquery()
        history = select(
            ranked.c.id,
            ranked.c.product_id,
            ranked.c.movement_type,
            ranked.c.quantity,
            ranked.c.previous_stock,
            ranked.c.created_at,
        ).where(ranked.c.rank <= history_per_product)
        return list(self.db.execute(union_all(in_range, history)).all())

    def movements_by_ids(self, ids: Sequence[int]) -> dict[int, StockMovement]:
        if not ids:
            return {}
        rows = self.db.scalars(
            select(StockMovement)
            .options(joinedload(StockMovement.product), joinedload(StockMovement.user))
            .where(StockMovement.id.in_(ids))
        ).all()
        return {m.id: m for m in rows}
