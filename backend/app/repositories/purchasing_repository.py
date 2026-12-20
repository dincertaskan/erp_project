from __future__ import annotations

from collections.abc import Collection, Sequence
from datetime import date
from decimal import Decimal

from sqlalchemy import Select, exists, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import (
    OPEN_PURCHASE_ORDER_STATUSES,
    Product,
    PurchaseOrder,
    PurchaseOrderCodeCounter,
    PurchaseOrderLine,
    PurchaseOrderStatus,
    PurchaseOrderStatusHistory,
    Supplier,
)
from app.repositories.search import contains_pattern


class SupplierRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, supplier_id: int) -> Supplier | None:
        return self.db.get(Supplier, supplier_id)

    def get_by_name(self, name: str) -> Supplier | None:
        return self.db.scalar(select(Supplier).where(func.lower(Supplier.name) == name.lower()))

    def product_counts(self, supplier_ids: Sequence[int]) -> dict[int, int]:
        if not supplier_ids:
            return {}
        rows = self.db.execute(
            select(Product.supplier_id, func.count())
            .where(Product.supplier_id.in_(supplier_ids), Product.is_active.is_(True))
            .group_by(Product.supplier_id)
        ).all()
        return {supplier_id: int(count) for supplier_id, count in rows}

    def list(
        self, *, search: str | None, is_active: bool | None, offset: int, limit: int
    ) -> tuple[list[Supplier], int]:
        query = select(Supplier)
        if search:
            pattern = contains_pattern(search)
            query = query.where(
                or_(Supplier.name.ilike(pattern), Supplier.contact_name.ilike(pattern), Supplier.email.ilike(pattern))
            )
        if is_active is not None:
            query = query.where(Supplier.is_active.is_(is_active))
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        items = self.db.scalars(query.order_by(Supplier.name, Supplier.id).offset(offset).limit(limit)).all()
        return list(items), total


def line_count_column():
    return (
        select(func.count())
        .where(PurchaseOrderLine.purchase_order_id == PurchaseOrder.id)
        .correlate(PurchaseOrder)
        .scalar_subquery()
        .label("line_count")
    )


def total_cost_column():
    return (
        select(func.coalesce(func.sum(PurchaseOrderLine.quantity * PurchaseOrderLine.unit_cost), 0))
        .where(PurchaseOrderLine.purchase_order_id == PurchaseOrder.id)
        .correlate(PurchaseOrder)
        .scalar_subquery()
        .label("total_cost")
    )


def late_condition(today: date):
    """Teslim beklenen ve beklenen tarihi geçmiş sipariş (bildirimler de aynı tanımı kullanır)."""
    return PurchaseOrder.status.in_(OPEN_PURCHASE_ORDER_STATUSES) & (PurchaseOrder.expected_date < today)


class PurchaseOrderRepository:
    def __init__(self, db: Session):
        self.db = db

    def next_code(self, year: int) -> str:
        """SAT-2026-000001: OrderRepository.next_code ile aynı yöntem, ayrı sayaç tablosu."""
        number = self.db.scalar(
            insert(PurchaseOrderCodeCounter)
            .values(year=year, last_value=1)
            .on_conflict_do_update(
                index_elements=[PurchaseOrderCodeCounter.year],
                set_={"last_value": PurchaseOrderCodeCounter.last_value + 1},
            )
            .returning(PurchaseOrderCodeCounter.last_value)
        )
        return f"SAT-{year}-{number:06d}"

    def _with_details(self) -> Select:
        return select(PurchaseOrder).options(
            joinedload(PurchaseOrder.supplier),
            joinedload(PurchaseOrder.created_by),
            selectinload(PurchaseOrder.lines).joinedload(PurchaseOrderLine.product),
            selectinload(PurchaseOrder.history).joinedload(PurchaseOrderStatusHistory.changed_by),
        )

    def get(self, order_id: int) -> PurchaseOrder | None:
        return self.db.scalar(
            self._with_details().where(PurchaseOrder.id == order_id).execution_options(populate_existing=True)
        )

    def lock(self, order_id: int) -> PurchaseOrder | None:
        """Siparişi kilitler: gönderme, teslim alma, düzenleme ve iptal aynı siparişte sırayla çalışır."""
        return self.db.scalar(
            select(PurchaseOrder)
            .options(selectinload(PurchaseOrder.lines))
            .where(PurchaseOrder.id == order_id)
            .with_for_update(of=PurchaseOrder)
            .execution_options(populate_existing=True)
        )

    def products(self, product_ids: Collection[int]) -> dict[int, Product]:
        if not product_ids:
            return {}
        rows = self.db.scalars(
            select(Product).options(joinedload(Product.supplier)).where(Product.id.in_(set(product_ids)))
        ).all()
        return {product.id: product for product in rows}

    def list(
        self,
        *,
        statuses: Collection[PurchaseOrderStatus],
        supplier_id: int | None,
        search: str | None,
        late_on: date | None,
        offset: int,
        product_id: int | None = None,
        limit: int,
    ) -> tuple[list[tuple[PurchaseOrder, int, Decimal]], int]:
        query = select(PurchaseOrder)
        if statuses:
            query = query.where(PurchaseOrder.status.in_(statuses))
        if supplier_id is not None:
            query = query.where(PurchaseOrder.supplier_id == supplier_id)
        if product_id is not None:
            query = query.where(
                exists().where(
                    PurchaseOrderLine.purchase_order_id == PurchaseOrder.id,
                    PurchaseOrderLine.product_id == product_id,
                )
            )
        if search:
            query = query.where(PurchaseOrder.code.ilike(contains_pattern(search)))
        if late_on is not None:
            query = query.where(late_condition(late_on))
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        rows = self.db.execute(
            query.add_columns(line_count_column(), total_cost_column())
            .options(joinedload(PurchaseOrder.supplier))
            .order_by(PurchaseOrder.created_at.desc(), PurchaseOrder.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return [(order, int(lines), Decimal(cost)) for order, lines, cost in rows], total

    def late(self, today: date) -> list[PurchaseOrder]:
        return list(
            self.db.scalars(
                select(PurchaseOrder)
                .options(joinedload(PurchaseOrder.supplier))
                .where(late_condition(today))
                .order_by(PurchaseOrder.expected_date, PurchaseOrder.id)
            ).all()
        )
