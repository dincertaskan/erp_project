from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.models import (
    AuditEvent,
    Customer,
    Order,
    OrderStatus,
    OrderStatusHistory,
    Product,
    RecordSource,
    StockMovementType,
    User,
    UserRole,
)
from app.repositories.order_repository import OrderFilters, OrderRepository
from app.schemas.common import PageParams
from app.schemas.order import (
    BulkShipRequest,
    BulkShipResult,
    OrderAction,
    OrderCreateRequest,
    OrderDetail,
    OrderListItem,
    OrderMovementOut,
    OrderPage,
    OrderRef,
    PickList,
    ShipmentRequest,
    Shortage,
)
from app.services import audit, customer_stats
from app.services.delivery import delivery_window
from app.services.order_builder import build_order
from app.services.stock_ledger import (
    InsufficientStockError,
    apply_movement,
    commit_stock_changes,
    flush_stock_changes,
    lock_products,
    shortage,
    with_retry,
)


@dataclass(frozen=True)
class Transition:
    sources: frozenset[OrderStatus]
    target: OrderStatus
    roles: frozenset[UserRole]


# Sipariş durum makinesi (FR-13, FR-14). Tamamlanan ve iptal edilen siparişler son durumdur.
TRANSITIONS: dict[OrderAction, Transition] = {
    OrderAction.APPROVE: Transition(
        frozenset({OrderStatus.PENDING}), OrderStatus.PREPARING, frozenset({UserRole.ADMIN})
    ),
    OrderAction.SHIP: Transition(
        frozenset({OrderStatus.PREPARING}), OrderStatus.SHIPPED, frozenset({UserRole.ADMIN, UserRole.WAREHOUSE})
    ),
    OrderAction.COMPLETE: Transition(
        frozenset({OrderStatus.SHIPPED}), OrderStatus.COMPLETED, frozenset({UserRole.ADMIN})
    ),
    OrderAction.CANCEL: Transition(
        frozenset({OrderStatus.PENDING, OrderStatus.PREPARING}), OrderStatus.CANCELLED, frozenset({UserRole.ADMIN})
    ),
}

# Depo personeli yalnızca uygulamada oluşturulmuş, hazırlanan ve kargolanan siparişleri görür. Olist'ten
# aktarılan açık siparişler salt okunur olduğu için depo iş kuyruğuna girmez.
WAREHOUSE_STATUSES = frozenset({OrderStatus.PREPARING, OrderStatus.SHIPPED})

TIMESTAMP_FIELDS = {
    OrderStatus.PREPARING: "approved_at",
    OrderStatus.SHIPPED: "shipped_at",
    OrderStatus.COMPLETED: "completed_at",
    OrderStatus.CANCELLED: "cancelled_at",
}


def allowed_actions(order: Order, role: UserRole) -> list[OrderAction]:
    # Olist'ten aktarılan geçmiş siparişler salt okunurdur (karar 14: stok hareketi oluşturmaz).
    if order.source == RecordSource.OLIST:
        return []
    return [
        action
        for action, transition in TRANSITIONS.items()
        if order.status in transition.sources and role in transition.roles
    ]


def visible_statuses(viewer: User) -> frozenset[OrderStatus] | None:
    return WAREHOUSE_STATUSES if viewer.role == UserRole.WAREHOUSE else None


def compose_address(customer: Customer) -> str | None:
    parts = [part for part in (customer.address, customer.city) if part]
    return ", ".join(parts) or None


class OrderService:
    """Panelden sipariş yönetimi: oluşturma (FR-12), listeleme ve durum geçişleri (FR-13, FR-14, FR-15)."""

    def __init__(self, db: Session):
        self.db = db
        self.orders = OrderRepository(db)

    # --- Okuma ---

    def list(self, viewer: User, page: PageParams, filters: OrderFilters) -> OrderPage:
        visible = visible_statuses(viewer)
        if visible is not None:
            filters.statuses = visible & set(filters.statuses) if filters.statuses is not None else visible
            filters.source = RecordSource.APP
        rows, total = self.orders.list(filters, offset=page.offset, limit=page.page_size)
        counts = self.orders.counts_by_status(filters)
        if visible is not None:
            counts = {status: count for status, count in counts.items() if status in visible}
        items = [
            OrderListItem.model_validate(
                {
                    **_order_fields(order),
                    "item_count": item_count,
                    "stock_sufficient": stock_sufficient,
                    "allowed_actions": allowed_actions(order, viewer.role),
                }
            )
            for order, item_count, stock_sufficient in rows
        ]
        return OrderPage(items=items, total=total, page=page.page, page_size=page.page_size, counts_by_status=counts)

    def detail(self, viewer: User, order_id: int) -> OrderDetail:
        order = self.orders.get_detail(order_id)
        if order is None:
            raise NotFoundError("Sipariş bulunamadı.")
        visible = visible_statuses(viewer)
        if visible is not None and (order.status not in visible or order.source != RecordSource.APP):
            raise ForbiddenError("Bu siparişi görüntüleme yetkiniz yok.")

        shortages = []
        if order.status == OrderStatus.PENDING:
            shortages = [
                Shortage.model_validate(shortage(item.product, item.quantity))
                for item in order.items
                if item.quantity > item.product.stock
            ]
        return OrderDetail.model_validate(
            {
                **_order_fields(order),
                "customer": order.customer,
                "shipping_address": order.shipping_address,
                "note": order.note,
                "created_by": order.created_by,
                "approved_at": order.approved_at,
                "shipped_at": order.shipped_at,
                "completed_at": order.completed_at,
                "cancelled_at": order.cancelled_at,
                "tracking_number": order.tracking_number,
                "carrier": order.carrier,
                "estimated_delivery": delivery_window(order),
                "item_count": len(order.items),
                "items": order.items,
                "history": order.history,
                "movements": [OrderMovementOut.model_validate(m) for m in self.orders.movements(order.id)],
                "shortages": shortages,
                "stock_sufficient": not shortages if order.status == OrderStatus.PENDING else None,
                "allowed_actions": allowed_actions(order, viewer.role),
            }
        )

    # --- Oluşturma ---

    def create(self, actor: User, data: OrderCreateRequest) -> OrderDetail:
        customer = self.db.get(Customer, data.customer_id)
        if customer is None:
            raise AppError(
                "Müşteri bulunamadı.",
                code="CUSTOMER_NOT_FOUND",
                details=[{"field": "customer_id", "message": "Müşteri bulunamadı."}],
            )
        if not customer.is_active:
            raise AppError("Pasif müşteri adına sipariş oluşturulamaz.", code="CUSTOMER_INACTIVE")

        ids = [i.product_id for i in data.items]
        products = {p.id: p for p in self.db.scalars(select(Product).where(Product.id.in_(ids)))}
        missing = [i.product_id for i in data.items if i.product_id not in products]
        if missing:
            raise AppError("Ürün bulunamadı.", code="PRODUCT_NOT_FOUND", details={"product_ids": missing})
        inactive = [products[i.product_id].name for i in data.items if not products[i.product_id].is_active]
        if inactive:
            raise AppError(
                f"Pasif ürünler siparişe eklenemez: {', '.join(inactive)}.",
                code="PRODUCT_INACTIVE",
                details={"products": inactive},
            )

        order = build_order(
            self.db,
            customer=customer,
            lines=[(products[i.product_id], i.quantity) for i in data.items],
            payment_method=data.payment_method,
            shipping_address=data.shipping_address or compose_address(customer),
            note=data.note,
            created_by_id=actor.id,
            changed_by_id=actor.id,
        )
        self.db.commit()
        return self.detail(actor, order.id)

    # --- Durum geçişleri ---

    def transition(
        self, actor: User, order_id: int, action: OrderAction, shipment: ShipmentRequest | None = None
    ) -> OrderDetail:
        with_retry(self.db, lambda: self._transition(actor, order_id, action, shipment))
        return self.detail(actor, order_id)

    def ship(self, actor: User, order_id: int, shipment: ShipmentRequest) -> OrderDetail:
        return self.transition(actor, order_id, OrderAction.SHIP, shipment)

    def _transition(
        self, actor: User, order_id: int, action: OrderAction, shipment: ShipmentRequest | None = None
    ) -> None:
        order = self.orders.lock(order_id)
        if order is None:
            raise NotFoundError("Sipariş bulunamadı.")
        if actor.role not in TRANSITIONS[action].roles:
            raise ForbiddenError("Bu işlem için yetkiniz yok.")
        if action not in allowed_actions(order, actor.role):
            raise ConflictError("Sipariş bu durumdayken bu işlem yapılamaz.", code="INVALID_TRANSITION")
        self._apply(actor, order, action, shipment)
        # Stok yazmaları önce gönderilir: iyimser moddaki çakışma yeniden denenebilir hataya dönüşsün.
        flush_stock_changes(self.db)
        customer_stats.refresh(self.db, order.customer_id)
        commit_stock_changes(self.db)

    def _apply(self, actor: User, order: Order, action: OrderAction, shipment: ShipmentRequest | None = None) -> None:
        """Kilitli ve geçişe uygun siparişte durumu değiştirir; stok, denetim ve durum geçmişi dahil. Commit etmez."""
        transition = TRANSITIONS[action]
        previous = order.status
        if action == OrderAction.APPROVE:
            self._deduct_stock(actor, order)
        elif action == OrderAction.CANCEL and previous == OrderStatus.PREPARING:
            self._return_stock(actor, order)

        if transition.target == OrderStatus.CANCELLED:
            audit.record(
                self.db,
                AuditEvent.ORDER_CANCELLED,
                actor=actor,
                entity_type="order",
                entity_id=order.id,
                entity_label=order.order_code,
                old={"status": previous.value},
                new={"status": OrderStatus.CANCELLED.value},
            )
        if shipment is not None:
            order.tracking_number, order.carrier = shipment.tracking_number, shipment.carrier
        order.status = transition.target
        setattr(order, TIMESTAMP_FIELDS[transition.target], datetime.now(UTC))
        order.history.append(
            OrderStatusHistory(from_status=previous, to_status=transition.target, changed_by_id=actor.id)
        )

    def update_shipment(self, actor: User, order_id: int, shipment: ShipmentRequest) -> OrderDetail:
        """Kargolanmış siparişin takip numarasını ve kargo firmasını düzeltir (PBI-59)."""
        order = self.orders.lock(order_id)
        if order is None:
            raise NotFoundError("Sipariş bulunamadı.")
        if order.status != OrderStatus.SHIPPED or order.source != RecordSource.APP:
            raise ConflictError(
                "Takip numarası yalnızca Kargolandı durumundaki siparişlerde düzenlenebilir.",
                code="SHIPMENT_NOT_EDITABLE",
            )
        old = {"tracking_number": order.tracking_number, "carrier": order.carrier}
        new = {"tracking_number": shipment.tracking_number, "carrier": shipment.carrier}
        if old != new:
            order.tracking_number, order.carrier = shipment.tracking_number, shipment.carrier
            audit.record(
                self.db,
                AuditEvent.ORDER_SHIPMENT_UPDATED,
                actor=actor,
                entity_type="order",
                entity_id=order.id,
                entity_label=order.order_code,
                old=old,
                new=new,
            )
        self.db.commit()
        return self.detail(actor, order_id)

    # --- Toplu depo işlemleri (PBI-56) ---

    def _bulk_orders(self, viewer: User, order_ids: list[int], *, lock: bool) -> list[Order]:
        orders = self.orders.get_many(order_ids, lock=lock)
        # Depo personelinin göremediği siparişler (detaydaki gibi) bulunamadı sayılır.
        visible = visible_statuses(viewer)
        if visible is not None:
            orders = [o for o in orders if o.status in visible and o.source == RecordSource.APP]
        missing = sorted(set(order_ids) - {order.id for order in orders})
        if missing:
            raise NotFoundError("Sipariş bulunamadı.", details={"order_ids": missing})
        return orders

    def pick_list(self, viewer: User, order_ids: list[int]) -> PickList:
        """Hazırlanan siparişlerin kalemlerini ürün başına toplar (SKU sırasıyla)."""
        orders = self._bulk_orders(viewer, order_ids, lock=False)
        invalid = [o.order_code for o in orders if not _preparing_app_order(o)]
        if invalid:
            raise OrdersNotPreparingError(invalid, status_code=422)

        lines: dict[int, dict] = {}
        for order in orders:
            for item in order.items:
                line = lines.setdefault(
                    item.product_id,
                    {
                        "product_id": item.product_id,
                        "sku": item.product.sku,
                        "name": item.product.name,
                        "quantity": 0,
                        "orders": [],
                    },
                )
                line["quantity"] += item.quantity
                line["orders"].append({"id": order.id, "order_code": order.order_code, "quantity": item.quantity})
        sorted_lines = sorted(lines.values(), key=lambda line: (line["sku"], line["product_id"]))
        return PickList.model_validate(
            {
                "orders": [
                    {"id": o.id, "order_code": o.order_code, "customer": o.customer, "item_count": len(o.items)}
                    for o in orders
                ],
                "lines": sorted_lines,
                "total_quantity": sum(line["quantity"] for line in sorted_lines),
            }
        )

    def bulk_ship(self, actor: User, data: BulkShipRequest) -> BulkShipResult:
        """Seçilen siparişleri tek işlemde kargoya verir: biri bile uygun değilse hiçbiri değişmez (409)."""
        orders = self._bulk_orders(actor, data.order_ids, lock=True)
        shipments = {shipment.order_id: shipment for shipment in data.shipments}
        invalid = [o.order_code for o in orders if OrderAction.SHIP not in allowed_actions(o, actor.role)]
        if invalid:
            raise OrdersNotPreparingError(invalid, status_code=409)
        for order in orders:
            self._apply(actor, order, OrderAction.SHIP, shipments.get(order.id))
        commit_stock_changes(self.db)
        return BulkShipResult(shipped=[OrderRef(id=o.id, order_code=o.order_code) for o in orders])

    def _deduct_stock(self, actor: User, order: Order) -> None:
        """Onay tek işlemde yapılır: bir kalemde bile stok yetmezse hiçbir şey değişmez ve tüm eksikler bildirilir."""
        products = lock_products(self.db, [item.product_id for item in order.items])
        shortages = [
            shortage(products[item.product_id], item.quantity)
            for item in order.items
            if item.quantity > products[item.product_id].stock
        ]
        if shortages:
            raise InsufficientStockError(shortages)
        for item in order.items:
            apply_movement(
                self.db,
                products[item.product_id],
                movement_type=StockMovementType.ORDER_OUT,
                quantity=item.quantity,
                user_id=actor.id,
                order_id=order.id,
                description=f"{order.order_code} siparişi onaylandı",
            )

    def _return_stock(self, actor: User, order: Order) -> None:
        products = lock_products(self.db, [item.product_id for item in order.items])
        for item in order.items:
            apply_movement(
                self.db,
                products[item.product_id],
                movement_type=StockMovementType.CANCEL_RETURN,
                quantity=item.quantity,
                user_id=actor.id,
                order_id=order.id,
                description=f"{order.order_code} siparişi iptal edildi",
            )


class OrdersNotPreparingError(AppError):
    code = "ORDERS_NOT_PREPARING"

    def __init__(self, order_codes: list[str], *, status_code: int):
        super().__init__(
            f"Yalnızca Hazırlanıyor durumundaki siparişler işlenebilir: {', '.join(order_codes)}.",
            details={"order_codes": order_codes},
        )
        self.status_code = status_code


def _preparing_app_order(order: Order) -> bool:
    # Olist siparişleri salt okunurdur; depo iş kuyruğuna girmez.
    return order.status == OrderStatus.PREPARING and order.source == RecordSource.APP


def _order_fields(order: Order) -> dict:
    return {
        "id": order.id,
        "order_code": order.order_code,
        "created_at": order.created_at,
        "status": order.status,
        "customer": order.customer,
        "total_amount": order.total_amount,
        "payment_method": order.payment_method,
        "source": order.source,
    }
