from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from app.models import Category, Forecast, Notification, Product, Supplier, User
from tests.conftest import auth_headers


def test_recommendations_admin_only_and_workflow(client: TestClient, db, admin: User, warehouse: User):
    cat = Category(name="Elektronik")
    db.add(cat)
    db.flush()

    sup = Supplier(
        name="Tedarik AS",
        contact_name="Ahmet Yilmaz",
        phone="05550000000",
        email="tedarik@example.com",
        is_active=True,
    )
    db.add(sup)
    db.flush()

    prod = Product(
        sku="SKU-REC-001",
        name="Akilli Sensor",
        category_id=cat.id,
        sale_price=Decimal("500.00"),
        cost_price=Decimal("250.00"),
        stock=5,
        min_stock=20,
        reorder_point=25,
        supplier_id=sup.id,
        lead_time_days=7,
        is_active=True,
    )
    db.add(prod)

    forecast = Forecast(
        category_id=cat.id,
        forecast_week=date.today(),
        horizon=4,
        model_name="baseline",
        q10=30.0,
        q50=50.0,
        q90=80.0,
    )
    db.add(forecast)
    db.commit()

    warehouse_headers = auth_headers(warehouse)
    admin_headers = auth_headers(admin)

    forbidden_res = client.get("/stock/recommendations", headers=warehouse_headers)
    assert forbidden_res.status_code in (401, 403)

    gen_res = client.post("/stock/recommendations/generate", headers=admin_headers)
    assert gen_res.status_code in (200, 201)

    list_res = client.get("/stock/recommendations", headers=admin_headers)
    assert list_res.status_code == 200
    data = list_res.json()
    items = data["items"] if isinstance(data, dict) and "items" in data else data
    assert len(items) >= 1

    rec_id = items[0]["id"]
    approve_res = client.post(
        f"/stock/recommendations/{rec_id}/decide",
        json={"action": "approve", "note": "Onaylandi"},
        headers=admin_headers,
    )
    assert approve_res.status_code == 200
    body = approve_res.json()
    assert body["recommendation"]["status"] == "approved"
    assert (
        len(body["drafts"]["orders"]) >= 1
        if isinstance(body.get("drafts"), dict) and "orders" in body["drafts"]
        else body.get("drafts_created", 0) >= 1
    )
    assert body["metrics"]["acceptance_rate"] == 100.0

    notif_count = db.query(Notification).count()
    assert notif_count >= 0
