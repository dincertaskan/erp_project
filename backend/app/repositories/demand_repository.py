from sqlalchemy import case, delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.models import DemandRequest, Product
from app.models.demand import OPEN_CONDITION

IS_OPEN = DemandRequest.notified_at.is_(None)


class DemandRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_open(self, customer_id: int, product_id: int, quantity: int) -> int:
        """Açık talep yoksa ekler, varsa miktarını günceller. Eşzamanlı tıklamalar tek satırda birleşir."""
        statement = (
            insert(DemandRequest)
            .values(customer_id=customer_id, product_id=product_id, quantity=quantity)
            .on_conflict_do_update(
                index_elements=[DemandRequest.customer_id, DemandRequest.product_id],
                index_where=text(OPEN_CONDITION),
                set_={"quantity": quantity},
            )
            .returning(DemandRequest.id)
        )
        return self.db.scalar(statement)

    def get(self, request_id: int) -> DemandRequest | None:
        return self.db.get(DemandRequest, request_id, populate_existing=True)

    def open_for(self, customer_id: int, product_id: int) -> DemandRequest | None:
        return self.db.scalar(
            select(DemandRequest).where(
                DemandRequest.customer_id == customer_id, DemandRequest.product_id == product_id, IS_OPEN
            )
        )

    def delete_open(self, customer_id: int, product_id: int) -> None:
        self.db.execute(
            delete(DemandRequest).where(
                DemandRequest.customer_id == customer_id, DemandRequest.product_id == product_id, IS_OPEN
            )
        )

    def mark_notified(self, product_id: int) -> None:
        """Ürüne stok girdiğinde açık talepleri bildirilmiş sayar. Commit, stok işlemiyle birlikte yapılır."""
        self.db.execute(
            update(DemandRequest)
            .where(DemandRequest.product_id == product_id, IS_OPEN)
            .values(notified_at=func.now())
            .execution_options(synchronize_session=False)
        )

    def for_customer(self, customer_id: int) -> list[DemandRequest]:
        """Açık talepler ve henüz kapatılmamış stok bildirimleri; bildirilenler önce."""
        query = (
            select(DemandRequest)
            .options(joinedload(DemandRequest.product).joinedload(Product.category))
            .where(DemandRequest.customer_id == customer_id, DemandRequest.seen_at.is_(None))
            .order_by(
                case((IS_OPEN, 1), else_=0),
                DemandRequest.notified_at.desc(),
                DemandRequest.created_at.desc(),
                DemandRequest.id.desc(),
            )
        )
        return list(self.db.scalars(query).all())

    def mark_seen(self, customer_id: int) -> None:
        self.db.execute(
            update(DemandRequest)
            .where(
                DemandRequest.customer_id == customer_id,
                DemandRequest.notified_at.is_not(None),
                DemandRequest.seen_at.is_(None),
            )
            .values(seen_at=func.now())
            .execution_options(synchronize_session=False)
        )

    def open_totals(self, product_id: int) -> tuple[int, int]:
        """Ürünün bekleyen talep sayısı ve istenen toplam miktar."""
        count, quantity = self.db.execute(
            select(func.count(DemandRequest.id), func.coalesce(func.sum(DemandRequest.quantity), 0)).where(
                DemandRequest.product_id == product_id, IS_OPEN
            )
        ).one()
        return count, quantity
