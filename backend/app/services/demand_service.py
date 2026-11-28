"""Kaçırılan talebin kaydı (PBI-54): stokta olmayan ürün için "Stoğa gelince haber ver".

Talepler stok girişinde app.services.stock_ledger.apply_movement içinde bildirilmiş sayılır; böylece elle
giriş, sipariş iptali iadesi gibi stoğu artıran her işlem açık talepleri kapatır.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import ConflictError, ForbiddenError, NotFoundError
from app.models import Category, Customer, Product, User
from app.repositories.demand_repository import DemandRepository
from app.schemas.shop import DemandRequestOut, MyDemandRequest
from app.services.shop_service import VISIBLE, catalog_product


class DemandService:
    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user
        self.demands = DemandRepository(db)

    def _customer(self) -> Customer:
        customer = self.user.customer
        if customer is None:
            raise ForbiddenError("Müşteri kaydınız bulunamadı.", code="NO_CUSTOMER_PROFILE")
        return customer

    def _visible_product(self, product_id: int) -> Product:
        product = self.db.scalar(
            select(Product)
            .join(Category, Category.id == Product.category_id)
            .where(*VISIBLE, Product.id == product_id)
            .options(joinedload(Product.category))
        )
        if product is None:
            raise NotFoundError("Bu ürün artık satışta değil.", code="PRODUCT_UNAVAILABLE")
        return product

    def request(self, product_id: int, quantity: int) -> DemandRequestOut:
        """Açık talep varsa yenisi açılmaz, miktarı güncellenir."""
        customer = self._customer()
        product = self._visible_product(product_id)
        if product.stock > 0:
            raise ConflictError("Bu ürün stokta; doğrudan sepete ekleyebilirsiniz.", code="PRODUCT_IN_STOCK")
        request_id = self.demands.upsert_open(customer.id, product.id, quantity)
        self.db.commit()
        return DemandRequestOut.model_validate(self.demands.get(request_id))

    def withdraw(self, product_id: int) -> None:
        """Açık talep yoksa da başarılı döner; istek tekrarlanabilir."""
        self.demands.delete_open(self._customer().id, product_id)
        self.db.commit()

    def open_request(self, product_id: int) -> DemandRequestOut | None:
        request = self.demands.open_for(self._customer().id, product_id)
        return DemandRequestOut.model_validate(request) if request is not None else None

    def mine(self) -> list[MyDemandRequest]:
        return [
            MyDemandRequest(
                id=r.id,
                product_id=r.product_id,
                quantity=r.quantity,
                created_at=r.created_at,
                notified_at=r.notified_at,
                product=catalog_product(r.product),
            )
            for r in self.demands.for_customer(self._customer().id)
        ]

    def mark_seen(self) -> None:
        """Stok bildirimi kapatıldı; bildirilen talepler bir daha gösterilmez."""
        self.demands.mark_seen(self._customer().id)
        self.db.commit()
