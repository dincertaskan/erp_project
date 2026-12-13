"""Satış, stok ve sipariş raporlarının sorguları (FR-18)."""

from __future__ import annotations

from collections.abc import Collection
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Row, and_, case, func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.domain.revenue import is_revenue
from app.models import Category, Customer, Order, OrderItem, OrderStatus, Product, StockMovement, StockMovementType
from app.repositories.order_repository import item_count_column
from app.schemas.report import SalesGroupBy

TIME_GROUPS = {SalesGroupBy.DAY, SalesGroupBy.WEEK, SalesGroupBy.MONTH}
INCOMING = (
    StockMovementType.IN,
    StockMovementType.CANCEL_RETURN,
    StockMovementType.COUNT_IN,
    StockMovementType.PURCHASE_IN,
)


class ReportRepository:
    def __init__(self, db: Session):
        self.db = db

    def _sqlite_bucket(self, unit: str, col):
        from sqlalchemy import func

        if unit == "year":
            return func.strftime("%Y-01-01", col)
        if unit == "month":
            return func.strftime("%Y-%m-01", col)
        if unit == "week":
            return func.strftime("%Y-%m-%d", col, "weekday 0", "-6 days")
        return func.strftime("%Y-%m-%d", col)

    def _is_sqlite(self) -> bool:
        bind = getattr(self.db, "bind", None) or self.db.get_bind()
        return getattr(getattr(bind, "dialect", None), "name", "") == "sqlite"

    def _sqlite_bucket(self, unit: str, col):
        from sqlalchemy import func

        if unit == "year":
            return func.strftime("%Y-01-01", col)
        if unit == "month":
            return func.strftime("%Y-%m-01", col)
        if unit == "week":
            return func.strftime("%Y-%m-%d", col, "weekday 0", "-6 days")
        return func.strftime("%Y-%m-%d", col)

    def _is_sqlite(self) -> bool:
        bind = getattr(self.db, "bind", None) or self.db.get_bind()
        return getattr(getattr(bind, "dialect", None), "name", "") == "sqlite"

    def sales_rows(self, start: datetime, end: datetime, group_by: SalesGroupBy, category_id: int | None) -> list[Row]:
        """Ciroya giren sipariş kalemlerinin gruplanmış toplamları.

        Satırlar etiket sütunlarıyla başlar (zaman gruplamasında dönem başı; ürün için id, SKU, ad; kategori için
        id, ad), ardından sipariş sayısı, adet, ciro ve güncel maliyetle hesaplanan maliyet gelir.
        """
        if group_by in TIME_GROUPS:
            local_time = func.timezone(clock.BUSINESS_TZ.key, Order.created_at)
            if self._is_sqlite():
                grp = group_by.value if hasattr(group_by, "value") else str(group_by)
                key = self._sqlite_bucket(grp, Order.created_at)
            else:
                key = func.date_trunc(group_by.value, local_time)
            label_columns = [key]
        elif group_by == SalesGroupBy.PRODUCT:
            label_columns = [Product.id, Product.sku, Product.name]
        else:
            label_columns = [Category.id, Category.name]

        quantity = func.sum(OrderItem.quantity)
        revenue = func.sum(OrderItem.line_total)
        cost = func.sum(OrderItem.quantity * Product.cost_price)
        query = (
            select(*label_columns, func.count(func.distinct(Order.id)), quantity, revenue, cost)
            .select_from(OrderItem)
            .join(Order, Order.id == OrderItem.order_id)
            .join(Product, Product.id == OrderItem.product_id)
            .join(Category, Category.id == Product.category_id)
            .where(is_revenue(), Order.created_at >= start, Order.created_at < end)
            .group_by(*label_columns)
        )
        if category_id is not None:
            query = query.where(Product.category_id == category_id)
        return list(self.db.execute(query).all())

    def sales_order_count(self, start: datetime, end: datetime, category_id: int | None) -> int:
        """Aralıktaki ciroya giren farklı sipariş sayısı (kategori süzgeci kalemlere uygulanır)."""
        query = (
            select(func.count(func.distinct(Order.id)))
            .select_from(OrderItem)
            .join(Order, Order.id == OrderItem.order_id)
            .join(Product, Product.id == OrderItem.product_id)
            .where(is_revenue(), Order.created_at >= start, Order.created_at < end)
        )
        if category_id is not None:
            query = query.where(Product.category_id == category_id)
        return self.db.scalar(query)

    def stock_rows(
        self, start: datetime, end: datetime, category_id: int | None
    ) -> list[tuple[Product, str, int, int, int]]:
        """Aktif ürünler için (ürün, kategori adı, dönem içi giriş, dönem içi çıkış, bitişten sonraki net değişim)."""
        incoming = StockMovement.movement_type.in_(INCOMING)
        signed = case((incoming, StockMovement.quantity), else_=-StockMovement.quantity)
        in_period = and_(StockMovement.created_at >= start, StockMovement.created_at < end)
        movements = (
            select(
                StockMovement.product_id.label("product_id"),
                func.sum(StockMovement.quantity).filter(in_period, incoming).label("stock_in"),
                func.sum(StockMovement.quantity).filter(in_period, ~incoming).label("stock_out"),
                func.sum(signed).filter(StockMovement.created_at >= end).label("after_end"),
            )
            .group_by(StockMovement.product_id)
            .subquery()
        )
        query = (
            select(
                Product,
                Category.name,
                func.coalesce(movements.c.stock_in, 0),
                func.coalesce(movements.c.stock_out, 0),
                func.coalesce(movements.c.after_end, 0),
            )
            .join(Category, Category.id == Product.category_id)
            .outerjoin(movements, movements.c.product_id == Product.id)
            .where(Product.is_active.is_(True))
            .order_by(Category.name, Product.name)
        )
        if category_id is not None:
            query = query.where(Product.category_id == category_id)
        return [tuple(row) for row in self.db.execute(query).all()]

    def orders(
        self,
        start: datetime,
        end: datetime,
        statuses: Collection[OrderStatus],
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[tuple[Order, str, int]], int, Decimal]:
        """Sayfadaki (sipariş, müşteri adı, kalem sayısı) satırları, toplam sipariş sayısı ve toplam tutar."""
        query = select(Order).where(Order.created_at >= start, Order.created_at < end)
        if statuses:
            query = query.where(Order.status.in_(statuses))
        total, total_amount = self.db.execute(
            select(func.count(), func.coalesce(func.sum(query.subquery().c.total_amount), 0))
        ).one()
        rows = self.db.execute(
            query.add_columns(Customer.full_name, item_count_column())
            .join(Customer, Customer.id == Order.customer_id)
            .order_by(Order.created_at.desc(), Order.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return [tuple(row) for row in rows], total, Decimal(total_amount)
