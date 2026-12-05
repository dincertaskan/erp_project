"""Müşteri tarafı (mağaza) sorguları: katalog ve müşterinin kendi siparişleri."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import (
    Category,
    CategoryAssociation,
    Order,
    OrderItem,
    OrderStatus,
    Product,
    ProductAssociation,
)
from app.repositories.search import contains_pattern
from app.schemas.shop import CatalogSort

# Karar 11: pasif kategorideki ürünler katalogda görünmez.
VISIBLE = (Product.is_active.is_(True), Category.is_active.is_(True))

SORTS = {
    CatalogSort.RECOMMENDED: (Product.stock <= 0, Product.name),  # stokta olanlar önce
    CatalogSort.PRICE_ASC: (Product.sale_price, Product.name),
    CatalogSort.PRICE_DESC: (Product.sale_price.desc(), Product.name),
    CatalogSort.NEWEST: (Product.created_at.desc(), Product.id.desc()),
    CatalogSort.NAME: (Product.name,),
}


@dataclass
class CatalogResult:
    products: list[Product]
    total: int
    min_price: Decimal | None
    max_price: Decimal | None


class ShopCatalogRepository:
    def __init__(self, db: Session):
        self.db = db

    def _visible(self) -> Select:
        return select(Product).join(Category, Category.id == Product.category_id).where(*VISIBLE)

    def categories_with_counts(self) -> list[tuple[Category, int]]:
        rows = self.db.execute(
            select(Category, func.count(Product.id))
            .join(Product, Product.category_id == Category.id)
            .where(*VISIBLE)
            .group_by(Category.id)
            .order_by(Category.name)
        ).all()
        return [(row[0], row[1]) for row in rows]

    def list(
        self,
        *,
        search: str | None,
        category_id: int | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        in_stock: bool,
        sort: CatalogSort,
        offset: int,
        limit: int,
    ) -> CatalogResult:
        query = self._visible()
        if search:
            pattern = contains_pattern(search)
            query = query.where(or_(Product.name.ilike(pattern), Product.sku.ilike(pattern)))
        if category_id is not None:
            query = query.where(Product.category_id == category_id)
        # Fiyat aralığı kaydırıcısının sınırları, fiyat filtresi uygulanmadan hesaplanır.
        visible = query.subquery()
        bounds = self.db.execute(select(func.min(visible.c.sale_price), func.max(visible.c.sale_price))).one()
        if min_price is not None:
            query = query.where(Product.sale_price >= min_price)
        if max_price is not None:
            query = query.where(Product.sale_price <= max_price)
        if in_stock:
            query = query.where(Product.stock > 0)
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        products = self.db.scalars(
            query.options(joinedload(Product.category)).order_by(*SORTS[sort], Product.id).offset(offset).limit(limit)
        ).all()
        return CatalogResult(products=list(products), total=total, min_price=bounds[0], max_price=bounds[1])

    def get(self, product_id: int) -> Product | None:
        return self.db.scalar(self._visible().options(joinedload(Product.category)).where(Product.id == product_id))

    def get_many(self, product_ids: Sequence[int]) -> list[Product]:
        return list(
            self.db.scalars(self._visible().options(joinedload(Product.category)).where(Product.id.in_(product_ids)))
        )

    def _suggestable(self, exclude_ids: Collection[int]) -> Select:
        """Öneri olarak gösterilebilecek ürünler: görünür, stokta ve listede olmayan."""
        query = self._visible().options(joinedload(Product.category)).where(Product.stock > 0)
        if exclude_ids:
            query = query.where(Product.id.not_in(exclude_ids))
        return query

    def related(self, product: Product, limit: int, exclude_ids: Collection[int] = ()) -> list[Product]:
        """Aynı kategorideki stokta olan diğer ürünler."""
        return list(
            self.db.scalars(
                self._suggestable([product.id, *exclude_ids])
                .where(Product.category_id == product.category_id)
                .order_by(Product.name)
                .limit(limit)
            ).all()
        )

    def bought_together(self, product_id: int, limit: int, exclude_ids: Collection[int] = ()) -> list[Product]:
        """Ürün düzeyi kurallardaki önerilebilir ürünler.

        "Bunu alanlar bunu da aldı" oranı (confidence) önce gelir; lift tek tük birlikte satılmış nadir ürünleri
        öne çıkarırdı (iki kez satılmış iki ürünün lift'i on binlerdedir).
        """
        return list(
            self.db.scalars(
                self._suggestable([product_id, *exclude_ids])
                .join(ProductAssociation, ProductAssociation.related_product_id == Product.id)
                .where(ProductAssociation.product_id == product_id)
                .order_by(
                    ProductAssociation.confidence.desc(),
                    ProductAssociation.lift.desc(),
                    ProductAssociation.pair_count.desc(),
                    Product.id,
                )
                .limit(limit)
            ).all()
        )

    def associated_categories(self, category_id: int, limit: int) -> list[int]:
        """Bu kategoriyle birlikte alınan kategoriler; en yüksek lift önce."""
        return list(
            self.db.scalars(
                select(CategoryAssociation.related_category_id)
                .where(CategoryAssociation.category_id == category_id)
                .order_by(CategoryAssociation.lift.desc(), CategoryAssociation.related_category_id)
                .limit(limit)
            ).all()
        )

    def popular_in_category(self, category_id: int, limit: int, exclude_ids: Collection[int] = ()) -> list[Product]:
        """Kategorinin en çok siparişe giren önerilebilir ürünleri (iptal edilen siparişler sayılmaz)."""
        orders = (
            select(func.count(OrderItem.id))
            .join(Order, Order.id == OrderItem.order_id)
            .where(OrderItem.product_id == Product.id, Order.status != OrderStatus.CANCELLED)
            .correlate(Product)
            .scalar_subquery()
        )
        return list(
            self.db.scalars(
                self._suggestable(exclude_ids)
                .where(Product.category_id == category_id)
                .order_by(orders.desc(), Product.name, Product.id)
                .limit(limit)
            ).all()
        )


@dataclass
class MyOrderFilters:
    statuses: Collection[OrderStatus] | None = None
    search: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None


class CustomerOrderRepository:
    """Tek müşterinin siparişleri; her sorgu müşteri id'siyle sınırlanır."""

    def __init__(self, db: Session, customer_id: int):
        self.db = db
        self.customer_id = customer_id

    def _query(self) -> Select:
        return (
            select(Order)
            .options(selectinload(Order.items).joinedload(OrderItem.product))
            .where(Order.customer_id == self.customer_id)
        )

    def list(self, filters: MyOrderFilters, *, offset: int, limit: int) -> tuple[list[Order], int]:
        query = self._query()
        if filters.statuses is not None:
            query = query.where(Order.status.in_(filters.statuses))
        if filters.search:
            query = query.where(Order.order_code.ilike(contains_pattern(filters.search)))
        if filters.date_from is not None:
            query = query.where(Order.created_at >= filters.date_from)
        if filters.date_to is not None:
            query = query.where(Order.created_at <= filters.date_to)
        total = self.db.scalar(select(func.count()).select_from(query.with_only_columns(Order.id).subquery()))
        orders = self.db.scalars(
            query.order_by(Order.created_at.desc(), Order.id.desc()).offset(offset).limit(limit)
        ).all()
        return list(orders), total

    def get_detail(self, order_id: int) -> Order | None:
        # Durum geçmişi yalnızca detaydaki zaman çizelgesi için yüklenir; liste özeti kullanmaz.
        return self.db.scalar(self._query().options(selectinload(Order.history)).where(Order.id == order_id))

    def lock(self, order_id: int) -> Order | None:
        return self.db.scalar(
            select(Order)
            .where(Order.id == order_id, Order.customer_id == self.customer_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
