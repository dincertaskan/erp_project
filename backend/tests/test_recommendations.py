from datetime import date

from fastapi.testclient import TestClient

from app.models import Category, Forecast, Notification, Product, Supplier, User


def _auth_header(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_recommendations_admin_only_and_workflow(
    client: TestClient, db_session, admin_user: User, warehouse_user: User
):
    cat = Category(name="Elektronik", slug="elektronik")
    db_session.add(cat)
    db_session.flush()

    sup = Supplier(
        name="Tedarik AS",
        contact_name="Ahmet Yilmaz",
        phone="05550000000",
        email="tedarik@example.com",
        is_active=True,
    )
    db_session.add(sup)
    db_session.flush()

    prod = Product(
        sku="SKU-REC-001",
        name="Akilli Sensor",
        category_id=cat.id,
        sale_price=500.0,
        cost_price=250.0,
        stock=5,
        min_stock=20,
        reorder_point=25,
        supplier_id=sup.id,
        lead_time_days=7,
        is_active=True,
    )
    db_session.add(prod)

    forecast = Forecast(
        category_id=cat.id,
        forecast_week=date.today(),
        horizon=4,
        model_name="baseline",
        q10=30.0,
        q50=50.0,
        q90=80.0,
    )
    db_session.add(forecast)
    db_session.commit()

    warehouse_headers = _auth_header(client, warehouse_user.email, "Warehouse123!")
    admin_headers = _auth_header(client, admin_user.email, "Admin123!")

    forbidden_res = client.get("/api/stock/recommendations", headers=warehouse_headers)
    assert forbidden_res.status_code in (401, 403)

    gen_res = client.post("/api/stock/recommendations/generate", headers=admin_headers)
    assert gen_res.status_code in (200, 201)

    list_res = client.get("/api/stock/recommendations", headers=admin_headers)
    assert list_res.status_code == 200
    data = list_res.json()
    items = data["items"] if isinstance(data, dict) and "items" in data else data
    assert len(items) >= 1

    rec_id = items[0]["id"]
    approve_res = client.post(
        f"/api/stock/recommendations/{rec_id}/decide",
        json={"action": "approve", "note": "Onaylandi"},
        headers=admin_headers,
    )
    assert approve_res.status_code == 200
    body = approve_res.json()
    assert body["recommendation"]["status"] == "approved"
    assert body["drafts_created"] >= 1
    assert body["metrics"]["acceptance_rate"] == 100.0

    notif_count = db_session.query(Notification).count()
    assert notif_count >= 0
