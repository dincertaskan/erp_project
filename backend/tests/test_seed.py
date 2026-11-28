from sqlalchemy import func, select

from app.core.security import verify_password
from app.models import Customer, Product, StockMovement, StockMovementType, User, UserRole
from app.seed import PRODUCTS, seed
from app.services import stock_ledger

PASSWORD = "Demo1234"


def counts(db):
    return {model.__name__: db.scalar(select(func.count()).select_from(model)) for model in (User, Product, Customer)}


def test_seed_creates_one_account_per_role(db):
    seed(db, PASSWORD)

    roles = set(db.scalars(select(User.role)))
    assert roles == {UserRole.ADMIN, UserRole.WAREHOUSE, UserRole.CUSTOMER}
    admin = db.scalar(select(User).where(User.role == UserRole.ADMIN))
    assert verify_password(PASSWORD, admin.password_hash)


def test_seed_links_customer_account_to_customer_record(db):
    seed(db, PASSWORD)

    customer_user = db.scalar(select(User).where(User.role == UserRole.CUSTOMER))
    assert customer_user.customer is not None
    assert customer_user.customer.email == customer_user.email


def test_seed_records_initial_stock_as_movements(db):
    seed(db, PASSWORD)

    stocked = {p[0]: p[5] for p in PRODUCTS if p[5] > 0}
    movements = db.scalars(select(StockMovement).join(Product)).all()
    assert len(movements) == len(stocked)
    for movement in movements:
        assert movement.movement_type == StockMovementType.IN
        assert movement.description == "Başlangıç stoğu"
        assert (movement.previous_stock, movement.new_stock) == (0, stocked[movement.product.sku])
        assert movement.product.stock == movement.new_stock


def test_seed_writes_initial_stock_through_stock_ledger(db, monkeypatch):
    calls = []
    original = stock_ledger.apply_movement
    monkeypatch.setattr(stock_ledger, "apply_movement", lambda *a, **kw: calls.append(kw) or original(*a, **kw))

    seed(db, PASSWORD)

    assert sorted(c["quantity"] for c in calls) == sorted(p[5] for p in PRODUCTS if p[5] > 0)


def test_seed_is_idempotent(db):
    seed(db, PASSWORD)
    first = counts(db)
    seed(db, PASSWORD)

    assert counts(db) == first


def test_seeded_accounts_can_log_in(client, db):
    seed(db, PASSWORD)

    for email in ("yonetici@example.com", "depo@example.com", "musteri@example.com"):
        response = client.post("/auth/login", json={"email": email, "password": PASSWORD})
        assert response.status_code == 200, email
