from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.models import Customer, OrderStatus
from app.repositories.search import contains_pattern, escape_like
from app.schemas.customer import CustomerSort

# Karar 6: ciroya yalnızca onaylanmış ve iptal edilmemiş siparişler girer.
REVENUE_STATUSES = (OrderStatus.PREPARING, OrderStatus.SHIPPED, OrderStatus.COMPLETED)


@dataclass
class CustomerFilters:
    search: str | None = None
    city: str | None = None
    is_active: bool | None = None
    has_account: bool | None = None


# İstatistik sütunları müşteri kartında önceden hesaplanır (app.services.customer_stats).
SORT_COLUMNS = {
    CustomerSort.FULL_NAME: Customer.full_name,
    CustomerSort.CREATED_AT: Customer.created_at,
    CustomerSort.ORDER_COUNT: Customer.order_count,
    CustomerSort.TOTAL_SPENT: Customer.total_spent,
    CustomerSort.LAST_ORDER_AT: Customer.last_order_at,
}


class CustomerRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, customer_id: int) -> Customer | None:
        return self.db.get(Customer, customer_id)

    def get_by_email(self, email: str) -> Customer | None:
        return self.db.scalar(select(Customer).where(func.lower(Customer.email) == email.lower()))

    def _filtered(self, query: Select, filters: CustomerFilters) -> Select:
        if filters.search:
            pattern = contains_pattern(filters.search)
            query = query.where(
                or_(
                    Customer.full_name.ilike(pattern),
                    Customer.email.ilike(pattern),
                    Customer.phone.ilike(pattern),
                    Customer.company_name.ilike(pattern),
                )
            )
        if filters.city:
            query = query.where(Customer.city.ilike(escape_like(filters.city)))
        if filters.is_active is not None:
            query = query.where(Customer.is_active.is_(filters.is_active))
        if filters.has_account is not None:
            query = query.where(Customer.user_id.isnot(None) if filters.has_account else Customer.user_id.is_(None))
        return query

    def list(
        self, filters: CustomerFilters, *, sort: CustomerSort, descending: bool, offset: int, limit: int
    ) -> tuple[list[Customer], int]:
        query = self._filtered(select(Customer), filters)
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        column = SORT_COLUMNS[sort]
        order = column.desc().nulls_last() if descending else column.asc().nulls_first()
        # Eşitlik id ile aynı yönde çözülür: (sütun, id) indeksi ileri ya da geri taranır, tablo sıralanmaz.
        tiebreak = Customer.id.desc() if descending else Customer.id
        customers = self.db.scalars(query.order_by(order, tiebreak).offset(offset).limit(limit)).all()
        return list(customers), total

    def cities(self) -> list[str]:
        return list(
            self.db.scalars(
                select(Customer.city).where(Customer.city.isnot(None)).distinct().order_by(Customer.city)
            ).all()
        )
