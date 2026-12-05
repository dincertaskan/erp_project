from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import AuditEvent, Supplier, User
from app.repositories.purchasing_repository import SupplierRepository
from app.schemas.common import Page, PageParams
from app.schemas.purchasing import SupplierOut, SupplierRequest
from app.services import audit

NAME_TAKEN = "Bu isimde bir tedarikçi zaten var."
FIELDS = ("name", "contact_name", "phone", "email", "address", "note", "is_active")


def _values(supplier: Supplier) -> dict:
    return {field: getattr(supplier, field) for field in FIELDS}


class SupplierService:
    """Tedarikçi kartları (PBI-48). Tedarikçiler silinmez, pasife alınır; pasif tedarikçiye yeni sipariş verilmez."""

    def __init__(self, db: Session):
        self.db = db
        self.suppliers = SupplierRepository(db)

    def _out(self, supplier: Supplier, product_count: int | None = None) -> SupplierOut:
        if product_count is None:
            product_count = self.suppliers.product_counts([supplier.id]).get(supplier.id, 0)
        return SupplierOut.model_validate({**_values(supplier), **_meta(supplier), "product_count": product_count})

    def list(self, page: PageParams, *, search: str | None, is_active: bool | None) -> Page[SupplierOut]:
        items, total = self.suppliers.list(search=search, is_active=is_active, offset=page.offset, limit=page.page_size)
        counts = self.suppliers.product_counts([s.id for s in items])
        return Page[SupplierOut](
            items=[self._out(s, counts.get(s.id, 0)) for s in items],
            total=total,
            page=page.page,
            page_size=page.page_size,
        )

    def _get(self, supplier_id: int) -> Supplier:
        supplier = self.suppliers.get(supplier_id)
        if supplier is None:
            raise NotFoundError("Tedarikçi bulunamadı.")
        return supplier

    def detail(self, supplier_id: int) -> SupplierOut:
        return self._out(self._get(supplier_id))

    def _ensure_name_free(self, name: str, current_id: int | None = None) -> None:
        existing = self.suppliers.get_by_name(name)
        if existing is not None and existing.id != current_id:
            details = [{"field": "name", "message": NAME_TAKEN}]
            raise ConflictError(NAME_TAKEN, code="SUPPLIER_NAME_TAKEN", details=details)

    def create(self, actor: User, data: SupplierRequest) -> SupplierOut:
        self._ensure_name_free(data.name)
        supplier = Supplier(**data.model_dump())
        self.db.add(supplier)
        self.db.flush()
        audit.record(
            self.db,
            AuditEvent.SUPPLIER_CREATED,
            actor=actor,
            entity_type="supplier",
            entity_id=supplier.id,
            entity_label=supplier.name,
            new=_values(supplier),
        )
        self.db.commit()
        self.db.refresh(supplier)
        return self._out(supplier)

    def _apply(self, actor: User, supplier: Supplier, changes: dict) -> SupplierOut:
        old = _values(supplier)
        changed = [field for field, value in changes.items() if old[field] != value]
        if changed:
            for field in changed:
                setattr(supplier, field, changes[field])
            audit.record(
                self.db,
                AuditEvent.SUPPLIER_UPDATED,
                actor=actor,
                entity_type="supplier",
                entity_id=supplier.id,
                entity_label=supplier.name,
                old={field: old[field] for field in changed},
                new={field: changes[field] for field in changed},
            )
            self.db.commit()
            self.db.refresh(supplier)
        return self._out(supplier)

    def update(self, actor: User, supplier_id: int, data: SupplierRequest) -> SupplierOut:
        supplier = self._get(supplier_id)
        self._ensure_name_free(data.name, supplier.id)
        return self._apply(actor, supplier, data.model_dump())

    def set_status(self, actor: User, supplier_id: int, is_active: bool) -> SupplierOut:
        return self._apply(actor, self._get(supplier_id), {"is_active": is_active})


def _meta(supplier: Supplier) -> dict:
    return {"id": supplier.id, "created_at": supplier.created_at, "updated_at": supplier.updated_at}
