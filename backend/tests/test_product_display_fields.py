"""Görseli olmayan ürünlerde önyüzün kategori fotoğrafını seçebilmesi için yanıtlarda kategori bilgisi bulunur."""

from app.services.recommendation_service import RecommendationService
from tests.conftest import auth_headers
from tests.test_orders import create_order


def test_order_detail_items_include_product_category(client, admin, customer, make_product):
    product = make_product(stock=5)
    order = create_order(client, admin, customer, [(product, 1)]).json()

    body = client.get(f"/orders/{order['id']}", headers=auth_headers(admin)).json()

    category = body["items"][0]["product"]["category"]
    assert (category["id"], category["name"]) == (product.category.id, product.category.name)


def test_my_order_items_include_category_name(client, admin, customer, make_product):
    product = make_product(stock=5)
    order = create_order(client, admin, customer, [(product, 2)]).json()

    body = client.get(f"/me/orders/{order['id']}", headers=auth_headers(customer)).json()

    assert body["items"][0]["category_name"] == product.category.name
    assert body["items"][0]["image_url"] is None


def test_recommendations_include_product_image(client, db, admin, make_product):
    product = make_product(stock=1, min_stock=10)
    product.image_url = "https://cdn.example.com/urun.jpg"
    db.flush()
    RecommendationService(db).generate(category_id=product.category_id)

    rows = client.get("/stock/recommendations", headers=auth_headers(admin)).json()["items"]

    row = next(r for r in rows if r["product_id"] == product.id)
    assert row["image_url"] == "https://cdn.example.com/urun.jpg"
    assert row["category_name"] == product.category.name
