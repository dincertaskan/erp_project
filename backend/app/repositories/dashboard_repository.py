"""Yönetici paneli sorguları (FR-17). Satış sipariş tarihine (created_at) yazılır."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Row, func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.domain.revenue import is_revenue
from app.models import Order, OrderItem, OrderStatus, Product, RecordSource


class DashboardRepository:
    def __init__(self, db: Session):
        self.db = db

    def sales(self, start: datetime, end: datetime) -> tuple[Decimal, int]:
        """[start, end) aralığındaki ciro ve ciroya giren sipariş sayısı."""
        amount, count = self.db.execute(
            select(func.coalesce(func.sum(Order.total_amount), 0), func.count()).where(
                is_revenue(), Order.created_at >= start, Order.created_at < end
            )
        ).one()
        return Decimal(amount), count

    def pending_app_orders(self) -> int:
        # İş kuyruğu: Olist'ten aktarılan siparişler onaylanamaz, sayıya girmez.
        return self.db.scalar(
            select(func.count()).where(Order.status == OrderStatus.PENDING, Order.source == RecordSource.APP)
        )

    def sales_by_bucket(self, unit: str, start: datetime) -> dict[date, tuple[Decimal, int]]:
        """İstanbul saatine göre gün ya da ay (date_trunc birimi) başına ciro ve sipariş sayısı."""
        local_time = func.timezone(clock.BUSINESS_TZ.key, Order.created_at)
        bucket = func.date_trunc(unit, local_time).label("bucket")
        rows = self.db.execute(
            select(bucket, func.sum(Order.total_amount), func.count())
            .where(is_revenue(), Order.created_at >= start)
            .group_by(bucket)
        ).all()
        return {row[0].date(): (Decimal(row[1]), row[2]) for row in rows}

    def top_products(self, since: datetime, limit: int) -> list[Row]:
        """En çok satan ürünler: (id, SKU, ad, adet, ciro); adet, ciro ve id sırasıyla."""
        quantity = func.sum(OrderItem.quantity).label("quantity")
        revenue = func.sum(OrderItem.line_total).label("revenue")
        return list(
            self.db.execute(
                select(Product.id, Product.sku, Product.name, quantity, revenue)
                .join(OrderItem, OrderItem.product_id == Product.id)
                .join(Order, Order.id == OrderItem.order_id)
                .where(is_revenue(), Order.created_at >= since)
                .group_by(Product.id)
                .order_by(quantity.desc(), revenue.desc(), Product.id)
                .limit(limit)
            ).all()
        )
