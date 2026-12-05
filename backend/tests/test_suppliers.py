from sqlalchemy import select

from app.models import AuditEvent, AuditLog, Supplier
from tests.conftest import auth_headers


def create_supplier(client, admin, **fields):
    body = {"name": "Anadolu Elektronik", **fields}
    response = client.post("/suppliers", headers=auth_headers(admin), json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_admin_creates_a_supplier_with_contact_details(client, db, admin):
    body = create_supplier(
        client,
        admin,
        name="  Anadolu Elektronik  ",
        contact_name="Mehmet Yılmaz",
        phone="0212 555 00 00",
        email=" Satis@Anadolu.example ",
        address="İstanbul",
        note="",
    )

    assert body["name"] == "Anadolu Elektronik"
    assert body["email"] == "satis@anadolu.example"
    assert (body["contact_name"], body["note"], body["is_active"], body["product_count"]) == (
        "Mehmet Yılmaz",
        None,
        True,
        0,
    )
    log = db.scalar(select(AuditLog).where(AuditLog.event_type == AuditEvent.SUPPLIER_CREATED))
    assert (log.entity_type, log.entity_id, log.entity_label) == ("supplier", body["id"], "Anadolu Elektronik")
    assert log.new_value["phone"] == "0212 555 00 00"


def test_supplier_names_are_unique_case_insensitively(client, admin):
    create_supplier(client, admin)

    response = client.post("/suppliers", headers=auth_headers(admin), json={"name": "ANADOLU elektronik"})

    assert response.status_code == 409
    assert response.json()["code"] == "SUPPLIER_NAME_TAKEN"
    assert response.json()["details"] == [{"field": "name", "message": "Bu isimde bir tedarikçi zaten var."}]


def test_invalid_email_is_rejected(client, admin):
    response = client.post("/suppliers", headers=auth_headers(admin), json={"name": "Tedarikçi", "email": "yok"})

    assert response.status_code == 422


def test_update_records_only_changed_fields(client, db, admin):
    supplier = create_supplier(client, admin, phone="111")

    response = client.put(
        f"/suppliers/{supplier['id']}",
        headers=auth_headers(admin),
        json={"name": "Anadolu Elektronik", "phone": "222"},
    )

    assert response.status_code == 200
    assert response.json()["phone"] == "222"
    log = db.scalar(select(AuditLog).where(AuditLog.event_type == AuditEvent.SUPPLIER_UPDATED))
    assert (log.old_value, log.new_value) == ({"phone": "111"}, {"phone": "222"})


def test_unchanged_update_is_not_audited(client, db, admin):
    supplier = create_supplier(client, admin)

    client.put(f"/suppliers/{supplier['id']}", headers=auth_headers(admin), json={"name": "Anadolu Elektronik"})

    assert db.scalar(select(AuditLog).where(AuditLog.event_type == AuditEvent.SUPPLIER_UPDATED)) is None


def test_rename_to_an_existing_name_is_rejected(client, admin):
    create_supplier(client, admin, name="Birinci")
    second = create_supplier(client, admin, name="İkinci")

    response = client.put(f"/suppliers/{second['id']}", headers=auth_headers(admin), json={"name": "birinci"})

    assert response.json()["code"] == "SUPPLIER_NAME_TAKEN"


def test_status_toggle_is_audited(client, db, admin):
    supplier = create_supplier(client, admin)

    response = client.patch(
        f"/suppliers/{supplier['id']}/status", headers=auth_headers(admin), json={"is_active": False}
    )

    assert response.json()["is_active"] is False
    log = db.scalar(select(AuditLog).where(AuditLog.event_type == AuditEvent.SUPPLIER_UPDATED))
    assert log.new_value == {"is_active": False}


def test_list_filters_and_counts_active_products(client, db, admin, warehouse, make_product):
    active = create_supplier(client, admin, name="Aktif Tedarik", contact_name="Ayşe")
    passive = create_supplier(client, admin, name="Pasif Tedarik", is_active=False)
    for is_active in (True, True, False):
        make_product(is_active=is_active).supplier_id = active["id"]
    db.flush()

    everything = client.get("/suppliers", headers=auth_headers(warehouse)).json()
    only_active = client.get("/suppliers", params={"is_active": True}, headers=auth_headers(warehouse)).json()
    searched = client.get("/suppliers", params={"search": "ayş"}, headers=auth_headers(warehouse)).json()

    assert [s["name"] for s in everything["items"]] == ["Aktif Tedarik", "Pasif Tedarik"]
    assert everything["items"][0]["product_count"] == 2
    assert [s["id"] for s in only_active["items"]] == [active["id"]]
    assert [s["id"] for s in searched["items"]] == [active["id"]]
    assert client.get(f"/suppliers/{passive['id']}", headers=auth_headers(warehouse)).json()["is_active"] is False


def test_unknown_supplier_is_404(client, admin):
    assert client.get("/suppliers/999999", headers=auth_headers(admin)).status_code == 404


def test_warehouse_can_view_but_not_change_suppliers(client, admin, warehouse, customer):
    supplier = create_supplier(client, admin)

    assert client.get("/suppliers", headers=auth_headers(warehouse)).status_code == 200
    assert client.post("/suppliers", headers=auth_headers(warehouse), json={"name": "X Ltd"}).status_code == 403
    assert (
        client.put(f"/suppliers/{supplier['id']}", headers=auth_headers(warehouse), json={"name": "X Ltd"}).status_code
        == 403
    )
    assert client.get("/suppliers", headers=auth_headers(customer)).status_code == 403


# --- Ürün kartı: varsayılan tedarikçi ve tedarik süresi ---


def product_body(category_id, **fields):
    return {
        "name": "Tedarikli Ürün",
        "category_id": category_id,
        "sale_price": "100.00",
        "cost_price": "60.00",
        **fields,
    }


def test_product_keeps_default_supplier_and_lead_time(client, db, admin, make_category):
    supplier = create_supplier(client, admin)
    category = make_category()

    created = client.post(
        "/products",
        headers=auth_headers(admin),
        json=product_body(category.id, supplier_id=supplier["id"], lead_time_days=5),
    )

    assert created.status_code == 201, created.text
    body = created.json()
    assert body["supplier"] == {"id": supplier["id"], "name": "Anadolu Elektronik"}
    assert body["lead_time_days"] == 5
    listed = client.get("/products", params={"search": "Tedarikli"}, headers=auth_headers(admin)).json()["items"]
    assert listed[0]["supplier"]["id"] == supplier["id"]
    detail = client.get(f"/products/{body['id']}", headers=auth_headers(admin)).json()
    assert detail["lead_time_days"] == 5

    cleared = client.put(
        f"/products/{body['id']}",
        headers=auth_headers(admin),
        json=product_body(category.id, sku=body["sku"], supplier_id=None, lead_time_days=None),
    )
    assert (cleared.json()["supplier"], cleared.json()["lead_time_days"]) == (None, None)


def test_product_rejects_unknown_or_inactive_supplier(client, db, admin, make_category):
    category = make_category()
    passive = create_supplier(client, admin, name="Pasif", is_active=False)

    unknown = client.post("/products", headers=auth_headers(admin), json=product_body(category.id, supplier_id=999999))
    inactive = client.post(
        "/products", headers=auth_headers(admin), json=product_body(category.id, supplier_id=passive["id"])
    )
    negative = client.post("/products", headers=auth_headers(admin), json=product_body(category.id, lead_time_days=-1))

    assert unknown.json()["code"] == "SUPPLIER_NOT_FOUND"
    assert inactive.json()["code"] == "SUPPLIER_INACTIVE"
    assert negative.status_code == 422


def test_product_keeps_its_supplier_after_the_supplier_is_deactivated(client, db, admin, make_product):
    supplier = create_supplier(client, admin)
    product = make_product()
    product.supplier_id = supplier["id"]
    db.flush()
    client.patch(f"/suppliers/{supplier['id']}/status", headers=auth_headers(admin), json={"is_active": False})

    response = client.put(
        f"/products/{product.id}",
        headers=auth_headers(admin),
        json=product_body(product.category_id, sku=product.sku, name=product.name, supplier_id=supplier["id"]),
    )

    assert response.status_code == 200, response.text
    assert db.get(Supplier, supplier["id"]).is_active is False
