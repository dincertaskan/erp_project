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

    sup = Supplier(name="Tedarik A.Ş.", is_active=True)
    db_session.add(sup)
    db_session.flush()

    prod = Product(
        name="Kablosuz Mouse",
        sku="MS-100",
        category_id=cat.id,
        default_supplier_id=sup.id,
        lead_time_days=5,
        min_stock=10,
        reorder_point=15,
        unit_price=500.0,
        cost_price=250.0,
        is_active=True,
    )
    db_session.add(prod)
    db_session.flush()

    fc = Forecast(
        category_id=cat.id,
        forecast_week=date(2026, 12, 14),
        horizon=1,
        model_name="moving_average_4w",
        q10=12.0,
        q50=20.0,
        q90=30.0,
    )
    db_session.add(fc)
    db_session.commit()

    warehouse_headers = _auth_header(client, warehouse_user.email, "Warehouse123!")
    forbidden_res = client.get("/api/stock/recommendations", headers=warehouse_headers)
    assert forbidden_res.status_code == 403

    admin_headers = _auth_header(client, admin_user.email, "Admin123!")
    gen_res = client.post(
        "/api/stock/recommendations/generate",
        json={"category_id": cat.id, "horizon_weeks": 1, "holding_cost": 1.0, "shortage_cost": 5.0},
        headers=admin_headers,
    )
    assert gen_res.status_code == 201
    recs = gen_res.json()
    assert len(recs) == 1
    rec_id = recs[0]["id"]
    assert recs[0]["recommended_quantity"] >= 1
    assert len(recs[0]["reason"]) > 0

    notif = db_session.query(Notification).filter(Notification.entity_id == rec_id).first()
    assert notif is not None
    assert notif.link == "/stock/recommendations"

    approve_res = client.post(
        f"/api/stock/recommendations/{rec_id}/decide",
        json={"action": "approve", "note": "Onaylandı"},
        headers=admin_headers,
    )
    assert approve_res.status_code == 200
    body = approve_res.json()
    assert body["recommendation"]["status"] == "approved"
    assert body["drafts_created"] >= 1
    assert body["metrics"]["acceptance_rate"] == 100.0
