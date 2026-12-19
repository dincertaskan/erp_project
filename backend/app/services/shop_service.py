from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, ForbiddenError, NotFoundError
from app.models import AuditEvent, Customer, Order, OrderItem, OrderStatus, OrderStatusHistory, Product, User
from app.repositories.shop_repository import CustomerOrderRepository, MyOrderFilters, ShopCatalogRepository
from app.schemas.common import PageParams
from app.schemas.shop import (
    AlsoBoughtProduct,
    CartIssue,
    CartIssueType,
    CartLine,
    CartValidation,
    CatalogCategory,
    CatalogPage,
    CatalogProduct,
    CatalogProductDetail,
    CatalogSort,
    MyOrderDetail,
    MyOrderItem,
    MyOrderSummary,
    MyStatusStep,
    ShopOrderRequest,
    StatusGroup,
    SuggestionReason,
    availability,
)
from app.services import audit, customer_stats
from app.services.delivery import delivery_window
from app.services.order_builder import build_order

STATUS_GROUPS = {
    StatusGroup.ACTIVE: (OrderStatus.PENDING, OrderStatus.PREPARING, OrderStatus.SHIPPED),
    StatusGroup.COMPLETED: (OrderStatus.COMPLETED,),
    StatusGroup.CANCELLED: (OrderStatus.CANCELLED,),
}

PREVIEW_ITEMS = 3
RELATED_PRODUCTS = 4
ALSO_BOUGHT_PRODUCTS = 4
# Ürün kuralı yetmediğinde bakılan en fazla birlikte alınan kategori sayısı
ASSOCIATED_CATEGORIES = 3


def catalog_product(product: Product) -> CatalogProduct:
    return CatalogProduct(
        id=product.id,
        sku=product.sku,
        name=product.name,
        description=product.description,
        category=product.category,
        sale_price=product.sale_price,
        image_url=product.image_url,
        availability=availability(product.stock),
        available_qty=max(product.stock, 0),
    )


def _item(item: OrderItem) -> MyOrderItem:
    return MyOrderItem(
        product_id=item.product_id,
        sku=item.product.sku,
        name=item.product.name,
        image_url=item.product.image_url,
        category_name=item.product.category.name,
        quantity=item.quantity,
        unit_price=item.unit_price,
        line_total=item.line_total,
    )


class CatalogService:
    """Müşteri kataloğu (E-30, E-31): yalnızca aktif kategorilerdeki aktif ürünler, maliyet olmadan."""

    def __init__(self, db: Session):
        self.db = db
        self.catalog = ShopCatalogRepository(db)

    def categories(self) -> list[CatalogCategory]:
        return [
            CatalogCategory(id=c.id, name=c.name, color=c.color, product_count=count)
            for c, count in self.catalog.categories_with_counts()
        ]

    def products(
        self,
        page: PageParams,
        *,
        search: str | None,
        category_id: int | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
        in_stock: bool,
        sort: CatalogSort,
    ) -> CatalogPage:
        result = self.catalog.list(
            search=search,
            category_id=category_id,
            min_price=min_price,
            max_price=max_price,
            in_stock=in_stock,
            sort=sort,
            offset=page.offset,
            limit=page.page_size,
        )
        return CatalogPage(
            items=[catalog_product(p) for p in result.products],
            total=result.total,
            page=page.page,
            page_size=page.page_size,
            min_price=result.min_price,
            max_price=result.max_price,
        )

    def _visible_product(self, product_id: int) -> Product:
        product = self.catalog.get(product_id)
        if product is None:
            raise NotFoundError("Bu ürün artık satışta değil.", code="PRODUCT_UNAVAILABLE")
        return product

    def also_bought(self, product_id: int, limit: int = ALSO_BOUGHT_PRODUCTS) -> list[AlsoBoughtProduct]:
        """Ürün sayfasındaki "Bunu alanlar bunları da aldı" önerileri (PBI-55).

        Yalnızca görünür ve stokta olan ürünler önerilir, ürünün kendisi hiçbir zaman. Sıra:
        1) ürün düzeyi kurallar (confidence, sonra lift),
        2) birlikte alınan kategorilerin (lift'e göre) en çok siparişe giren ürünleri,
        3) aynı kategoriden ürünler (ürün sayfasındaki "related" listesiyle aynı sorgu).
        Olist siparişlerinin çoğu tek ürünlü olduğundan çoğu üründe 2. ve 3. adım devreye girer.
        """
        product = self._visible_product(product_id)
        picked: list[AlsoBoughtProduct] = []
        seen = {product.id}

        def add(products: Sequence[Product], reason: SuggestionReason) -> None:
            for p in products:
                if p.id not in seen and len(picked) < limit:
                    seen.add(p.id)
                    picked.append(AlsoBoughtProduct(**catalog_product(p).model_dump(), reason=reason))

        add(self.catalog.bought_together(product.id, limit), SuggestionReason.BOUGHT_TOGETHER)
        for category_id in self.catalog.associated_categories(product.category_id, ASSOCIATED_CATEGORIES):
            if len(picked) == limit:
                break
            add(self.catalog.popular_in_category(category_id, limit - len(picked), seen), SuggestionReason.CATEGORY)
        if len(picked) < limit:
            add(self.catalog.related(product, limit - len(picked), seen), SuggestionReason.CATEGORY)
        return picked

    def product(self, product_id: int) -> CatalogProductDetail:
        product = self._visible_product(product_id)
        related = self.catalog.related(product, RELATED_PRODUCTS)
        return CatalogProductDetail(
            **catalog_product(product).model_dump(), related=[catalog_product(p) for p in related]
        )

    def validate(self, lines: Sequence[CartLine]) -> tuple[dict[int, Product], CartValidation]:
        """Sepeti sunucudaki güncel bilgilerle karşılaştırır (UC-07 4a): satış dışı ürün, fiyat değişikliği, stok."""
        ids = [line.product_id for line in lines]
        products = {p.id: p for p in self.catalog.get_many(ids)}
        issues: list[CartIssue] = []
        for line in lines:
            product = products.get(line.product_id)
            if product is None:
                issues.append(
                    CartIssue(
                        product_id=line.product_id,
                        issue=CartIssueType.NOT_AVAILABLE,
                        message="Bu ürün artık satışta değil, lütfen sepetten çıkarın.",
                    )
                )
            elif product.sale_price != line.expected_price:
                issues.append(
                    CartIssue(
                        product_id=product.id,
                        issue=CartIssueType.PRICE_CHANGED,
                        message=f"Fiyat {line.expected_price} ₺ → {product.sale_price} ₺ olarak güncellendi.",
                        old_price=line.expected_price,
                        new_price=product.sale_price,
                    )
                )
            elif line.quantity > product.stock:
                issues.append(
                    CartIssue(
                        product_id=product.id,
                        issue=CartIssueType.INSUFFICIENT_STOCK,
                        message=(
                            f"Stokta yalnızca {product.stock} adet var."
                            if product.stock > 0
                            else "Bu ürün şu anda stokta yok."
                        ),
                        available_qty=max(product.stock, 0),
                    )
                )
        return products, CartValidation(products=[catalog_product(p) for p in products.values()], issues=issues)


class MyOrderService:
    """Müşterinin kendi siparişleri (E-32 – E-35, FR-16). Başkasının siparişi 404 döner."""

    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user

    def _customer(self, *, for_ordering: bool = False) -> Customer:
        customer = self.user.customer
        if customer is None:
            raise ForbiddenError("Müşteri kaydınız bulunamadı.", code="NO_CUSTOMER_PROFILE")
        if for_ordering and not customer.is_active:
            raise ForbiddenError("Müşteri kaydınız pasif; sipariş veremezsiniz.", code="CUSTOMER_INACTIVE")
        return customer

    def create(self, data: ShopOrderRequest) -> MyOrderDetail:
        customer = self._customer(for_ordering=True)
        products, validation = CatalogService(self.db).validate(data.items)
        if validation.issues:
            raise ConflictError(
                "Sepetinizdeki bazı ürünler değişti. Lütfen sepeti kontrol edin.",
                code="CART_CHANGED",
                details=[issue.model_dump(mode="json") for issue in validation.issues],
            )

        order = build_order(
            self.db,
            customer=customer,
            lines=[(products[line.product_id], line.quantity) for line in data.items],
            payment_method=data.payment_method,
            shipping_address=data.shipping_address,
            note=data.note,
            created_by_id=None,  # müşterinin kendisi oluşturdu
            changed_by_id=self.user.id,
        )
        self.db.commit()
        return self.detail(order.id)

    def _orders(self) -> CustomerOrderRepository:
        return CustomerOrderRepository(self.db, self._customer().id)

    def _summary(self, order: Order) -> dict:
        return {
            "id": order.id,
            "order_code": order.order_code,
            "created_at": order.created_at,
            "status": order.status,
            "total_amount": order.total_amount,
            "item_count": len(order.items),
            "preview": [_item(i) for i in order.items[:PREVIEW_ITEMS]],
            "can_cancel": order.status == OrderStatus.PENDING,
            "payment_method": order.payment_method,
        }

    def list(
        self, page: PageParams, *, group: StatusGroup | None, search: str | None, date_from, date_to
    ) -> tuple[list[MyOrderSummary], int]:
        filters = MyOrderFilters(
            statuses=STATUS_GROUPS[group] if group is not None else None,
            search=search,
            date_from=date_from,
            date_to=date_to,
        )
        orders, total = self._orders().list(filters, offset=page.offset, limit=page.page_size)
        return [MyOrderSummary(**self._summary(o)) for o in orders], total

    def _get(self, order_id: int) -> Order:
        order = self._orders().get_detail(order_id)
        if order is None:
            raise NotFoundError("Sipariş bulunamadı.")
        return order

    def detail(self, order_id: int) -> MyOrderDetail:
        order = self._get(order_id)
        return MyOrderDetail(
            **self._summary(order),
            items=[_item(i) for i in order.items],
            shipping_address=order.shipping_address,
            note=order.note,
            timeline=[MyStatusStep(status=h.to_status, at=h.changed_at) for h in order.history],
            tracking_number=order.tracking_number,
            carrier=order.carrier,
            estimated_delivery=delivery_window(order),
        )

    def cancel(self, order_id: int) -> MyOrderDetail:
        """Müşteri yalnızca onay bekleyen siparişini iptal edebilir; stok henüz düşülmediği için iade yoktur."""
        order = self._orders().lock(order_id)
        if order is None:
            raise NotFoundError("Sipariş bulunamadı.")
        if order.status != OrderStatus.PENDING:
            raise ConflictError("Siparişiniz onaylandığı için artık iptal edilemiyor.", code="CANNOT_CANCEL")
        audit.record(
            self.db,
            AuditEvent.ORDER_CANCELLED,
            actor=self.user,
            entity_type="order",
            entity_id=order.id,
            entity_label=order.order_code,
            old={"status": OrderStatus.PENDING.value},
            new={"status": OrderStatus.CANCELLED.value},
        )
        order.status = OrderStatus.CANCELLED
        order.cancelled_at = datetime.now(UTC)
        order.history.append(
            OrderStatusHistory(
                from_status=OrderStatus.PENDING, to_status=OrderStatus.CANCELLED, changed_by_id=self.user.id
            )
        )
        customer_stats.refresh(self.db, order.customer_id)
        self.db.commit()
        self.db.expire_all()
        return self.detail(order.id)
