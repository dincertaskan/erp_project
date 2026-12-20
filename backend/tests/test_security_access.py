"""Tüm API uçlarında kimlik doğrulama ve rol denetimi (OWASP A01).

Uç noktalar app.routes üzerinden toplanır; yeni eklenen bir uç nokta da otomatik olarak denetlenir.
"""

import re
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.routing import APIRoute, iter_route_contexts

from app.core.config import settings
from app.main import app
from app.models import Customer, Notification, NotificationType, Order, OrderStatus, User, UserRole
from tests.conftest import auth_headers

PUBLIC_ROUTES = {("GET", "/health"), ("POST", "/auth/register"), ("POST", "/auth/login")}
# Giriş yapmış her kullanıcının erişebildiği uçlar (rol kısıtı yok)
ANY_ROLE_ROUTES = {
    ("GET", "/auth/me"),
    ("PATCH", "/auth/me"),
    ("POST", "/auth/me/password"),
    ("POST", "/auth/logout"),
}
STAFF_PREFIXES = (
    "/users",
    "/products",
    "/stock",
    "/orders",
    "/customers",
    "/dashboard",
    "/reports",
    "/categories",
    "/audit-logs",
    "/suppliers",
    "/purchase-orders",
    "/notifications",
)
ADMIN_ONLY_PREFIXES = ("/users", "/customers", "/dashboard", "/reports", "/audit-logs")


def _allowed_roles(route: APIRoute) -> frozenset[UserRole] | None:
    """Uç noktanın bağımlılık ağacındaki require_roles kısıtını döndürür; yoksa None."""
    stack = list(route.dependant.dependencies)
    while stack:
        dependant = stack.pop()
        roles = getattr(dependant.call, "allowed_roles", None)
        if roles is not None:
            return roles
        stack.extend(dependant.dependencies)
    return None


def _endpoints() -> list[tuple[str, str, frozenset[UserRole] | None]]:
    endpoints = []
    # Dahil edilen router'lar app.routes içinde gruplanır; iter_route_contexts tam yollarıyla açar.
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        # OpenAPI/Swagger/ReDoc yolları APIRoute değildir ve herkese açıktır.
        if not isinstance(route, APIRoute):
            continue
        path = re.sub(r"\{[^}]+\}", "1", context.path)
        for method in sorted(context.methods - {"HEAD"}):
            endpoints.append((method, path, _allowed_roles(route)))
    return endpoints


ENDPOINTS = _endpoints()
PROTECTED = [(m, p, roles) for m, p, roles in ENDPOINTS if (m, p) not in PUBLIC_ROUTES]


def _ids(endpoints):
    return [f"{m} {p}" for m, p, _ in endpoints]


def test_route_inventory_is_complete():
    keys = {(m, p) for m, p, _ in ENDPOINTS}
    assert PUBLIC_ROUTES <= keys
    # Rol kısıtı olmayan korumalı uçlar yalnızca profil uçlarıdır; yeni bir uç rol belirtmeyi unutursa test kırılır.
    assert {(m, p) for m, p, roles in PROTECTED if roles is None} == ANY_ROLE_ROUTES
    assert len(PROTECTED) > 40


def test_assistant_validation_suite_is_admin_only():
    roles = {(m, p): r for m, p, r in ENDPOINTS}
    assert roles[("POST", "/assistant/validate")] == frozenset({UserRole.ADMIN})


def test_bulk_warehouse_routes_are_open_to_staff_only():
    roles = {(m, p): r for m, p, r in ENDPOINTS}
    staff = frozenset({UserRole.ADMIN, UserRole.WAREHOUSE})
    assert roles[("POST", "/orders/pick-list")] == staff
    assert roles[("POST", "/orders/bulk-ship")] == staff


@pytest.mark.parametrize(("method", "path", "roles"), PROTECTED, ids=_ids(PROTECTED))
def test_protected_routes_require_token(client, method, path, roles):
    response = client.request(method, path)

    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"
    assert response.headers["www-authenticate"] == "Bearer"


STAFF_ROUTES = [e for e in PROTECTED if e[1].startswith(STAFF_PREFIXES)]


@pytest.mark.parametrize(("method", "path", "roles"), STAFF_ROUTES, ids=_ids(STAFF_ROUTES))
def test_customer_is_forbidden_on_staff_routes(client, customer, method, path, roles):
    response = client.request(method, path, headers=auth_headers(customer))

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


ADMIN_ONLY_ROUTES = [e for e in PROTECTED if e[2] == frozenset({UserRole.ADMIN})]


def test_admin_only_prefixes_are_restricted_to_admin():
    for method, path, roles in PROTECTED:
        if path.startswith(ADMIN_ONLY_PREFIXES):
            assert roles == frozenset({UserRole.ADMIN}), f"{method} {path}"


@pytest.mark.parametrize(("method", "path", "roles"), ADMIN_ONLY_ROUTES, ids=_ids(ADMIN_ONLY_ROUTES))
def test_warehouse_is_forbidden_on_admin_routes(client, warehouse, method, path, roles):
    response = client.request(method, path, headers=auth_headers(warehouse))

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


CUSTOMER_ONLY_ROUTES = [e for e in PROTECTED if e[2] == frozenset({UserRole.CUSTOMER})]


@pytest.mark.parametrize(("method", "path", "roles"), CUSTOMER_ONLY_ROUTES, ids=_ids(CUSTOMER_ONLY_ROUTES))
def test_staff_is_forbidden_on_shop_routes(client, admin, warehouse, method, path, roles):
    for user in (admin, warehouse):
        response = client.request(method, path, headers=auth_headers(user))
        assert response.status_code == 403


# --- Asistan yalnızca personel içindir ---

STAFF_ROLES = frozenset({UserRole.ADMIN, UserRole.WAREHOUSE})
ASSISTANT_REQUESTS = [
    ("/assistant/query", {"query": "Kritik ürünler için sipariş taslağı oluştur"}),
    ("/assistant/confirm", {"tool": "create_purchase_draft", "query": "Kritik ürünler için sipariş taslağı oluştur"}),
]
ASSISTANT_IDS = [path for path, _ in ASSISTANT_REQUESTS]


def test_assistant_query_and_confirm_are_staff_only_routes():
    roles = {(m, p): r for m, p, r in ENDPOINTS}
    assert roles[("POST", "/assistant/query")] == STAFF_ROLES
    assert roles[("POST", "/assistant/confirm")] == STAFF_ROLES


@pytest.mark.parametrize(("path", "body"), ASSISTANT_REQUESTS, ids=ASSISTANT_IDS)
def test_customer_is_forbidden_on_assistant(client, customer, path, body):
    response = client.post(path, headers=auth_headers(customer), json=body)

    assert response.status_code == 403
    assert response.json()["code"] == "FORBIDDEN"


@pytest.mark.parametrize(("path", "body"), ASSISTANT_REQUESTS, ids=ASSISTANT_IDS)
def test_anonymous_is_unauthorized_on_assistant(client, path, body):
    response = client.post(path, json=body)

    assert response.status_code == 401


@pytest.mark.parametrize(("path", "body"), ASSISTANT_REQUESTS, ids=ASSISTANT_IDS)
def test_staff_can_use_assistant(client, admin, warehouse, path, body):
    for user in (admin, warehouse):
        response = client.post(path, headers=auth_headers(user), json=body)
        assert response.status_code not in (401, 403), f"{user.role} {path}"


# --- Token doğrulaması ---


def _token(**overrides):
    now = datetime.now(UTC)
    payload = {"sub": "1", "role": "admin", "ver": 0, "iat": now, "exp": now + timedelta(minutes=5), **overrides}
    payload = {k: v for k, v in payload.items() if v is not None}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def _forged_tokens(user_id: int) -> dict[str, str]:
    sub = str(user_id)
    return {
        "garbage": "not-a-jwt",
        "wrong_secret": jwt.encode({"sub": sub, "exp": datetime.now(UTC) + timedelta(minutes=5)}, "x" * 32),
        "expired": _token(sub=sub, exp=datetime.now(UTC) - timedelta(minutes=1)),
        "no_exp": _token(sub=sub, exp=None),
        "alg_none": jwt.encode({"sub": sub}, key=None, algorithm="none"),
        "unknown_user": _token(sub="999999999"),
        # Bu özellikten önce verilen token'larda sürüm yoktur.
        "no_version": _token(sub=sub, ver=None),
        "old_version": _token(sub=sub, ver=-1),
    }


@pytest.mark.parametrize(
    "kind", ["garbage", "wrong_secret", "expired", "no_exp", "alg_none", "unknown_user", "no_version", "old_version"]
)
def test_invalid_tokens_are_rejected(client, admin, kind):
    token = _forged_tokens(admin.id)[kind]

    response = client.get("/users", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_valid_admin_token_is_accepted(client, admin):
    assert client.get("/users", headers=auth_headers(admin)).status_code == 200


# --- IDOR: müşteri başka müşterinin siparişine erişemez ---


def _place_order(client, user, product):
    payload = {
        "items": [{"product_id": product.id, "quantity": 1, "expected_price": str(product.sale_price)}],
        "payment_method": "credit_card",
        "shipping_address": "Bağdat Cad. No: 5, İstanbul",
    }
    response = client.post("/me/orders", headers=auth_headers(user), json=payload)
    assert response.status_code == 201
    return response.json()


def test_customer_cannot_cancel_another_customers_order(client, db, make_user, customer, make_product):
    product = make_product(stock=100)
    theirs = _place_order(client, make_user(), product)

    response = client.post(f"/me/orders/{theirs['id']}/cancel", headers=auth_headers(customer))

    assert response.status_code == 404
    assert db.get(Order, theirs["id"]).status == OrderStatus.PENDING


def test_customer_cannot_read_another_customers_order(client, make_user, customer, make_product):
    product = make_product(stock=100)
    theirs = _place_order(client, make_user(), product)

    detail = client.get(f"/me/orders/{theirs['id']}", headers=auth_headers(customer))
    listed = client.get("/me/orders", headers=auth_headers(customer), params={"search": theirs["order_code"]})

    assert detail.status_code == 404
    assert listed.json()["total"] == 0


# --- Rol başına beklenen erişim matrisi (dönem sonu güvenlik kontrolü) ---
#
# Her uç nokta burada açıkça listelenir: yeni bir uç eklenip matrise yazılmazsa ya da bağımlılığındaki rol kısıtı
# matristen farklıysa test kırılır. Beklenen kodlar: anonim 401 (herkese açıklar hariç), izinli olmayan rol 403,
# izinli rol 401/403 dışında bir kod (gövdesiz istekte 404/422 de olabilir; önemli olan yetki katmanını geçmesi).

PUBLIC = "public"
ANY = "any"  # giriş yapmış her kullanıcı; rol denetimi (varsa) serviste yapılır
ADMIN = frozenset({UserRole.ADMIN})
STAFF = frozenset({UserRole.ADMIN, UserRole.WAREHOUSE})
CUSTOMER = frozenset({UserRole.CUSTOMER})

ACCESS_MATRIX: dict[tuple[str, str], object] = {
    ("GET", "/health"): PUBLIC,
    ("POST", "/auth/register"): PUBLIC,
    ("POST", "/auth/login"): PUBLIC,
    ("GET", "/auth/me"): ANY,
    ("PATCH", "/auth/me"): ANY,
    ("POST", "/auth/logout"): ANY,
    ("POST", "/auth/me/password"): ANY,
    # Asistan: uç noktada personel; satış raporu ve tahmin araçları ayrıca serviste yalnızca yönetici.
    ("GET", "/assistant/sample-queries"): STAFF,
    ("POST", "/assistant/query"): STAFF,
    ("POST", "/assistant/confirm"): STAFF,
    ("POST", "/assistant/validate"): ADMIN,
    ("GET", "/users"): ADMIN,
    ("PATCH", "/users/{user_id}/role"): ADMIN,
    ("PATCH", "/users/{user_id}/status"): ADMIN,
    ("GET", "/categories"): STAFF,
    ("POST", "/categories"): ADMIN,
    ("PUT", "/categories/{category_id}"): ADMIN,
    ("PATCH", "/categories/{category_id}/status"): ADMIN,
    ("GET", "/products"): STAFF,
    ("GET", "/products/next-sku"): ADMIN,
    ("GET", "/products/{product_id}"): STAFF,
    ("POST", "/products"): ADMIN,
    ("PUT", "/products/{product_id}"): ADMIN,
    ("PATCH", "/products/{product_id}/status"): ADMIN,
    ("GET", "/products/{product_id}/movements"): STAFF,
    ("POST", "/stock/movements"): STAFF,
    ("GET", "/stock/movements"): STAFF,
    ("GET", "/stock/critical"): STAFF,
    ("GET", "/stock/critical/count"): STAFF,
    ("GET", "/stock/out-of-stock"): STAFF,
    ("GET", "/stock/summary"): STAFF,
    ("GET", "/stock/anomalies"): ADMIN,
    ("GET", "/stock/anomalies/benchmark"): ADMIN,
    ("GET", "/stock/counts"): STAFF,
    ("POST", "/stock/counts"): STAFF,
    ("GET", "/stock/counts/{count_id}"): STAFF,
    ("PUT", "/stock/counts/{count_id}/lines"): STAFF,
    ("DELETE", "/stock/counts/{count_id}/lines/{product_id}"): STAFF,
    ("POST", "/stock/counts/{count_id}/complete"): STAFF,
    ("POST", "/stock/counts/{count_id}/cancel"): STAFF,
    ("GET", "/stock/recommendations"): ADMIN,
    ("GET", "/stock/recommendations/metrics"): ADMIN,
    ("POST", "/stock/recommendations/generate"): ADMIN,
    ("POST", "/stock/recommendations/{recommendation_id}/decide"): ADMIN,
    ("GET", "/suppliers"): STAFF,
    ("GET", "/suppliers/{supplier_id}"): STAFF,
    ("POST", "/suppliers"): ADMIN,
    ("PUT", "/suppliers/{supplier_id}"): ADMIN,
    ("PATCH", "/suppliers/{supplier_id}/status"): ADMIN,
    # Satın alma: depo görür ve teslim alır; oluşturma, düzenleme, gönderme ve iptal yöneticinindir.
    ("GET", "/purchase-orders"): STAFF,
    ("POST", "/purchase-orders"): ADMIN,
    ("POST", "/purchase-orders/drafts"): ADMIN,
    ("GET", "/purchase-orders/{order_id}"): STAFF,
    ("PUT", "/purchase-orders/{order_id}"): ADMIN,
    ("POST", "/purchase-orders/{order_id}/send"): ADMIN,
    ("POST", "/purchase-orders/{order_id}/receive"): STAFF,
    ("POST", "/purchase-orders/{order_id}/cancel"): ADMIN,
    ("GET", "/customers"): ADMIN,
    ("GET", "/customers/cities"): ADMIN,
    ("POST", "/customers"): ADMIN,
    ("GET", "/customers/{customer_id}"): ADMIN,
    ("PUT", "/customers/{customer_id}"): ADMIN,
    ("PATCH", "/customers/{customer_id}/status"): ADMIN,
    ("POST", "/customers/{customer_id}/invite"): ADMIN,
    ("GET", "/customers/{customer_id}/orders"): ADMIN,
    ("GET", "/orders"): STAFF,
    ("POST", "/orders"): ADMIN,
    ("POST", "/orders/pick-list"): STAFF,
    ("POST", "/orders/bulk-ship"): STAFF,
    ("GET", "/orders/{order_id}"): STAFF,
    ("POST", "/orders/{order_id}/approve"): ADMIN,
    ("POST", "/orders/{order_id}/ship"): STAFF,
    ("PUT", "/orders/{order_id}/shipment"): STAFF,
    ("POST", "/orders/{order_id}/complete"): ADMIN,
    ("POST", "/orders/{order_id}/cancel"): ADMIN,
    ("GET", "/dashboard/summary"): ADMIN,
    ("GET", "/dashboard/sales-trend"): ADMIN,
    ("GET", "/dashboard/top-products"): ADMIN,
    ("GET", "/catalog/categories"): CUSTOMER,
    ("GET", "/catalog/products"): CUSTOMER,
    ("GET", "/catalog/products/{product_id}"): CUSTOMER,
    ("GET", "/catalog/products/{product_id}/also-bought"): CUSTOMER,
    ("POST", "/catalog/products/{product_id}/demand"): CUSTOMER,
    ("DELETE", "/catalog/products/{product_id}/demand"): CUSTOMER,
    ("POST", "/me/cart/validate"): CUSTOMER,
    ("POST", "/me/orders"): CUSTOMER,
    ("GET", "/me/orders"): CUSTOMER,
    ("GET", "/me/orders/{order_id}"): CUSTOMER,
    ("POST", "/me/orders/{order_id}/cancel"): CUSTOMER,
    ("GET", "/me/demand-requests"): CUSTOMER,
    ("POST", "/me/demand-requests/seen"): CUSTOMER,
    ("GET", "/reports/sales"): ADMIN,
    ("GET", "/reports/stock"): ADMIN,
    ("GET", "/reports/orders"): ADMIN,
    ("GET", "/audit-logs"): ADMIN,
    # Bildirimler: personel; her kullanıcı yalnızca kendi bildirimlerini görür (aşağıdaki IDOR testleri).
    ("GET", "/notifications"): STAFF,
    ("GET", "/notifications/unread-count"): STAFF,
    ("POST", "/notifications/read-all"): STAFF,
    ("POST", "/notifications/{notification_id}/read"): STAFF,
    ("GET", "/forecasts"): ADMIN,
    ("POST", "/forecasts/run"): ADMIN,
}


def _matrix_params(keys):
    return [pytest.param(*key, id=f"{key[0]} {key[1]}") for key in keys]


def _route_roles_by_template() -> dict[tuple[str, str], frozenset[UserRole] | None]:
    roles = {}
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if not isinstance(route, APIRoute):
            continue
        for method in context.methods - {"HEAD"}:
            roles[(method, context.path)] = _allowed_roles(route)
    return roles


ROUTE_ROLES = _route_roles_by_template()


def test_access_matrix_lists_every_route():
    assert set(ROUTE_ROLES) == set(ACCESS_MATRIX)


@pytest.mark.parametrize(("method", "path"), _matrix_params(sorted(ACCESS_MATRIX)))
def test_route_dependencies_match_the_access_matrix(method, path):
    expected = ACCESS_MATRIX[(method, path)]
    actual = ROUTE_ROLES[(method, path)]

    assert actual == (None if expected in (PUBLIC, ANY) else expected)


@pytest.fixture
def role_users(db):
    """Matris testi için her rolden bir kullanıcı. Tokenla giriş yapıldığından şifre özeti gerekmez (bcrypt yavaş)."""
    users = {}
    for role in UserRole:
        user = User(
            full_name=f"Matris {role.value}", email=f"matrix-{role.value}@example.com", password_hash="-", role=role
        )
        db.add(user)
        db.flush()
        if role == UserRole.CUSTOMER:
            db.add(Customer(user_id=user.id, full_name=user.full_name, email=user.email))
            db.flush()
        users[role] = user
    return users


MATRIX_PROTECTED = sorted(key for key, expected in ACCESS_MATRIX.items() if expected != PUBLIC)


@pytest.mark.parametrize(("method", "path"), _matrix_params(MATRIX_PROTECTED))
def test_each_role_gets_the_expected_status(client, role_users, method, path):
    expected = ACCESS_MATRIX[(method, path)]
    url = re.sub(r"\{[^}]+\}", "1", path)

    assert client.request(method, url).status_code == 401
    for role in (UserRole.CUSTOMER, UserRole.WAREHOUSE, UserRole.ADMIN):
        status = client.request(method, url, headers=auth_headers(role_users[role])).status_code
        if expected == ANY or role in expected:
            assert status not in (401, 403), f"{role.value}: {status}"
        else:
            assert status == 403, f"{role.value}: {status}"


# --- Asistan: araç düzeyindeki rol denetimi servistedir ---


@pytest.mark.parametrize(
    ("role", "query", "status"),
    [
        (UserRole.CUSTOMER, "Kritik stok nedir?", 403),
        (UserRole.WAREHOUSE, "Kritik stok nedir?", 200),
        (UserRole.WAREHOUSE, "Son 30 gunun satis raporu nedir?", 403),
        (UserRole.WAREHOUSE, "Tahminleri listele", 403),
        (UserRole.ADMIN, "Tahminleri listele", 200),
    ],
)
def test_assistant_read_tools_follow_the_role_rules(client, role_users, role, query, status):
    response = client.post("/assistant/query", headers=auth_headers(role_users[role]), json={"query": query})

    assert response.status_code == status


def test_customer_cannot_confirm_assistant_actions(client, role_users):
    response = client.post(
        "/assistant/confirm",
        headers=auth_headers(role_users[UserRole.CUSTOMER]),
        json={"tool": "create_purchase_draft", "query": "taslak oluştur"},
    )

    assert response.status_code == 403


# --- IDOR: bildirimler yalnızca sahibine ---


def test_notification_list_and_count_show_only_own_notifications(client, db, role_users):
    admin, warehouse = role_users[UserRole.ADMIN], role_users[UserRole.WAREHOUSE]
    db.add(
        Notification(
            user_id=warehouse.id, type=NotificationType.CRITICAL_STOCK, title="Depo", entity_type="product", entity_id=1
        )
    )
    db.flush()

    listed = client.get("/notifications", headers=auth_headers(admin))
    count = client.get("/notifications/unread-count", headers=auth_headers(admin))
    read_all = client.post("/notifications/read-all", headers=auth_headers(admin))

    assert listed.json()["total"] == 0
    assert count.json() == {"count": 0}
    assert read_all.json() == {"count": 0}
    assert client.get("/notifications/unread-count", headers=auth_headers(warehouse)).json() == {"count": 1}
