"""Birliktelik kuralı madenciliği için sepet sayımları ve kural tablolarının yazılması (PBI-55)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from enum import StrEnum

from sqlalchemy import delete, func, insert, select
from sqlalchemy.orm import Session, aliased

from app.domain.associations import BasketCounts, Rule
from app.models import CategoryAssociation, Order, OrderItem, OrderStatus, Product, ProductAssociation

BATCH_SIZE = 1000


class Level(StrEnum):
    PRODUCT = "product"
    CATEGORY = "category"


class AssociationRepository:
    def __init__(self, db: Session):
        self.db = db

    def basket_counts(self, level: Level, *, min_pair_count: int) -> BasketCounts:
        """İptal edilmemiş tüm siparişler (uygulama ve Olist) sepettir; öğe ürün ya da ürünün kategorisidir.

        Çiftler veritabanında sayılır ve yalnızca eşiği geçenler döner; tekil sayımlar tüm öğeler içindir.
        """
        item = OrderItem.product_id if level is Level.PRODUCT else Product.category_id
        query = select(OrderItem.order_id.label("basket"), item.label("item")).join(
            Order, Order.id == OrderItem.order_id
        )
        if level is Level.CATEGORY:
            query = query.join(Product, Product.id == OrderItem.product_id)
        basket = query.where(Order.status != OrderStatus.CANCELLED).distinct().subquery()

        total = self.db.scalar(select(func.count(func.distinct(basket.c.basket)))) or 0
        items = {item: n for item, n in self.db.execute(select(basket.c.item, func.count()).group_by(basket.c.item))}
        left, right = aliased(basket), aliased(basket)
        together = func.count()
        pairs = self.db.execute(
            select(left.c.item, right.c.item, together)
            .join(right, (right.c.basket == left.c.basket) & (left.c.item < right.c.item))
            .group_by(left.c.item, right.c.item)
            .having(together >= min_pair_count)
        ).all()
        return BasketCounts(baskets=total, items=items, pairs={(a, b): n for a, b, n in pairs})

    def replace_all(self, product_rules: Sequence[Rule], category_rules: Sequence[Rule], computed_at: datetime) -> None:
        """Eski kuralları siler ve yenilerini toplu ekler; commit çağırana aittir (tek işlem)."""
        for model, left, right, rules in (
            (ProductAssociation, "product_id", "related_product_id", product_rules),
            (CategoryAssociation, "category_id", "related_category_id", category_rules),
        ):
            self.db.execute(delete(model))
            rows = [
                {
                    left: r.antecedent,
                    right: r.consequent,
                    "pair_count": r.pair_count,
                    "support": r.support,
                    "confidence": r.confidence,
                    "lift": r.lift,
                    "computed_at": computed_at,
                }
                for r in rules
            ]
            for i in range(0, len(rows), BATCH_SIZE):
                self.db.execute(insert(model), rows[i : i + BATCH_SIZE])

    def multi_product_baskets(self) -> int:
        """En az iki farklı ürün içeren iptal edilmemiş sipariş sayısı (seyreklik ölçüsü)."""
        per_order = (
            select(OrderItem.order_id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(Order.status != OrderStatus.CANCELLED)
            .group_by(OrderItem.order_id)
            .having(func.count(func.distinct(OrderItem.product_id)) >= 2)
            .subquery()
        )
        return self.db.scalar(select(func.count()).select_from(per_order)) or 0

    def product_count(self) -> int:
        return self.db.scalar(select(func.count()).select_from(Product)) or 0
