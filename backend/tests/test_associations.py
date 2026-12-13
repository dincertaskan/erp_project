"""Birlikte alınan ürünler önerisi (PBI-55)."""

from contextlib import nullcontext
from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.domain.associations import BasketCounts, count_baskets, coverage, mine_rules
from app.models import (
    CategoryAssociation,
    Order,
    OrderItem,
    OrderStatus,
    PaymentMethod,
    ProductAssociation,
)
from app.repositories.association_repository import AssociationRepository, Level
from app.services.association_service import AssociationService
from tests.conftest import auth_headers, unique

NOW = datetime(2026, 12, 5, 12, tzinfo=UTC)


# --- Kural madenciliği (elle hesaplanmış küçük sepetler) ---

# N = 5; n(1) = 3, n(2) = 3, n(3) = 1, n(4) = 1; n(1,2) = 2, n(1,3) = 1
BASKETS = [[1, 2], [2, 1, 1], [1, 3], [2], [4]]


def rule_map(rules):
    return {(r.antecedent, r.consequent): r for r in rules}


def test_counts_baskets_as_sets_and_skips_empty_ones():
    counts = count_baskets([*BASKETS, []])

    assert counts.baskets == 5
    assert counts.items == {1: 3, 2: 3, 3: 1, 4: 1}
    assert counts.pairs == {(1, 2): 2, (1, 3): 1}


def test_support_confidence_and_lift():
    rules = rule_map(mine_rules(count_baskets(BASKETS), min_pair_count=1))

    assert set(rules) == {(1, 2), (2, 1), (1, 3), (3, 1)}
    one_two = rules[(1, 2)]
    assert one_two.pair_count == 2
    assert one_two.support == pytest.approx(2 / 5)
    assert one_two.confidence == pytest.approx(2 / 3)
    assert one_two.lift == pytest.approx((2 / 3) / (3 / 5))  # 10/9
    # Confidence yöne bağlıdır, lift simetriktir.
    assert rules[(1, 3)].confidence == pytest.approx(1 / 3)
    assert rules[(3, 1)].confidence == pytest.approx(1.0)
    assert rules[(1, 3)].lift == rules[(3, 1)].lift == pytest.approx(5 / 3)
    assert rules[(3, 1)].support == pytest.approx(1 / 5)


def test_minimum_pair_count_drops_one_off_pairs():
    rules = mine_rules(count_baskets(BASKETS), min_pair_count=2)

    assert {(r.antecedent, r.consequent) for r in rules} == {(1, 2), (2, 1)}
    assert coverage(rules) == {1, 2}
    assert mine_rules(count_baskets(BASKETS), min_pair_count=3) == []


def test_pairs_bought_together_less_than_by_chance_are_not_rules():
    # n(1) = n(2) = 3, n(1,2) = 2, N = 4: confidence 2/3 < P(2) = 3/4 → lift 8/9
    counts = count_baskets([[1, 2], [1, 2], [1], [2]])

    assert mine_rules(counts, min_pair_count=1) == []
    lenient = mine_rules(counts, min_pair_count=1, min_lift=0.5)
    assert [r.lift for r in lenient] == [pytest.approx(8 / 9)] * 2


def test_rules_are_ordered_by_confidence_then_lift():
    # 1 → 2: confidence 2/2, 1 → 3: confidence 2/2 ama 3 daha yaygın (lift düşük), 1 → 4: 1/2
    counts = BasketCounts(baskets=10, items={1: 2, 2: 2, 3: 5, 4: 1}, pairs={(1, 2): 2, (1, 3): 2, (1, 4): 1})

    rules = [r for r in mine_rules(counts, min_pair_count=1) if r.antecedent == 1]

    assert [r.consequent for r in rules] == [2, 3, 4]


def test_minimum_pair_count_must_be_positive():
    with pytest.raises(ValueError):
        mine_rules(count_baskets(BASKETS), min_pair_count=0)


# --- Veritabanı ---


@pytest.fixture
def basket(db, customer):
    def order(*products, status=OrderStatus.COMPLETED):
        o = Order(
            order_code=unique("ASSOC"),
            customer_id=customer.customer.id,
            status=status,
            payment_method=PaymentMethod.CREDIT_CARD,
            total_amount=sum(p.sale_price for p in products),
        )
        for p in products:
            o.items.append(OrderItem(product=p, quantity=1, unit_price=p.sale_price, line_total=p.sale_price))
        db.add(o)
        db.flush()
        return o

    return order


def test_repository_counts_match_the_reference(db, make_category, make_product, basket):
    shoes, socks = make_category(), make_category()
    a, b = make_product(shoes), make_product(shoes)
    c = make_product(socks)
    basket(a, b, c)
    basket(a, b)
    basket(a, c, status=OrderStatus.CANCELLED)  # iptal edilen sepet sayılmaz
    basket(b)

    repo = AssociationRepository(db)
    products = repo.basket_counts(Level.PRODUCT, min_pair_count=1)
    categories = repo.basket_counts(Level.CATEGORY, min_pair_count=1)

    assert {k: products.items[k] for k in (a.id, b.id, c.id)} == {a.id: 2, b.id: 3, c.id: 1}
    assert products.pairs[(a.id, b.id)] == 2
    assert products.pairs[tuple(sorted((a.id, c.id)))] == 1
    assert categories.items[shoes.id] == 3  # aynı kategoriden iki ürün sepette bir kez sayılır
    assert categories.pairs[(shoes.id, socks.id)] == 1
    assert (b.id, c.id) not in repo.basket_counts(Level.PRODUCT, min_pair_count=2).pairs
    assert repo.multi_product_baskets() >= 2


def stored_rules(db):
    return {
        (r.product_id, r.related_product_id): r
        for r in db.scalars(select(ProductAssociation).where(ProductAssociation.computed_at == NOW))
    }


def test_recompute_writes_rules_and_is_idempotent(db, make_category, make_product, basket):
    category = make_category()
    a, b, c = (make_product(category) for _ in range(3))
    for _ in range(3):
        basket(a, b)
    basket(a, c)  # tek sefer: varsayılan eşiğin (2) altında
    for _ in range(4):
        basket(c)

    first = AssociationService(db).recompute(now=NOW)
    rules = stored_rules(db)
    second = AssociationService(db).recompute(now=NOW)

    assert set(rules) >= {(a.id, b.id), (b.id, a.id)}
    assert (a.id, c.id) not in rules
    assert rules[(a.id, b.id)].pair_count == 3
    assert rules[(a.id, b.id)].confidence == pytest.approx(3 / 4)
    assert rules[(b.id, a.id)].confidence == pytest.approx(1.0)
    assert first == second
    assert len(stored_rules(db)) == first.product_rules
    assert first.covered_products >= 2 and first.multi_product_baskets >= 4


def test_recompute_replaces_old_rules(db, make_category, make_product):
    old = datetime(2025, 1, 1, tzinfo=UTC)
    first, second = make_category(), make_category()
    a, b = make_product(first), make_product(first)
    db.add(
        ProductAssociation(
            product_id=a.id, related_product_id=b.id, pair_count=9, support=1, confidence=1, lift=9, computed_at=old
        )
    )
    db.add(
        CategoryAssociation(
            category_id=first.id,
            related_category_id=second.id,
            pair_count=9,
            support=1,
            confidence=1,
            lift=9,
            computed_at=old,
        )
    )
    db.flush()

    AssociationService(db).recompute(now=NOW)

    assert db.scalar(select(ProductAssociation).where(ProductAssociation.computed_at == old)) is None
    assert db.scalar(select(CategoryAssociation).where(CategoryAssociation.computed_at == old)) is None


def test_category_rules_need_their_own_threshold(db, make_category, make_product, basket):
    garden, tools, other = make_category(), make_category(), make_category()
    g, t, o = make_product(garden), make_product(tools), make_product(other)
    for _ in range(3):
        basket(g, t)
    basket(g, o)
    for _ in range(20):
        basket(make_product(other))

    AssociationService(db).recompute(now=NOW, min_category_pair_count=3)
    pairs = set(
        db.execute(
            select(CategoryAssociation.category_id, CategoryAssociation.related_category_id).where(
                CategoryAssociation.computed_at == NOW
            )
        ).all()
    )

    assert (garden.id, tools.id) in pairs and (tools.id, garden.id) in pairs
    assert (garden.id, other.id) not in pairs


# --- Öneri listesi ve uç nokta ---


def add_rule(db, source, target, confidence, lift=10.0):
    db.add(
        ProductAssociation(
            product_id=source.id,
            related_product_id=target.id,
            pair_count=3,
            support=0.01,
            confidence=confidence,
            lift=lift,
            computed_at=NOW,
        )
    )
    db.flush()


def add_category_rule(db, source, target, lift):
    db.add(
        CategoryAssociation(
            category_id=source.id,
            related_category_id=target.id,
            pair_count=5,
            support=0.01,
            confidence=0.1,
            lift=lift,
            computed_at=NOW,
        )
    )
    db.flush()


def also_bought(client, user, product, **params):
    return client.get(f"/catalog/products/{product.id}/also-bought", params=params, headers=auth_headers(user))


def suggestions(client, user, product, **params):
    response = also_bought(client, user, product, **params)
    assert response.status_code == 200
    return [(item["id"], item["reason"]) for item in response.json()]


def test_rules_first_then_associated_categories_then_same_category(
    client, db, customer, make_category, make_product, basket
):
    home, textile, garden = make_category(), make_category(), make_category()
    product = make_product(home)
    strong, weak = make_product(textile), make_product(garden)
    add_rule(db, product, weak, confidence=0.2, lift=500)
    add_rule(db, product, strong, confidence=0.6, lift=50)
    # Birlikte alınan kategori: en çok siparişe giren ürün önce
    popular, quiet = make_product(textile, name="B"), make_product(textile, name="A")
    basket(popular)
    basket(popular)
    add_category_rule(db, home, textile, lift=2.0)
    sibling = make_product(home, name="Aynı kategori")

    items = suggestions(client, customer, product, limit=5)

    assert items == [
        (strong.id, "birlikte_alinan"),
        (weak.id, "birlikte_alinan"),
        (popular.id, "kategori"),
        (quiet.id, "kategori"),
        (sibling.id, "kategori"),
    ]
    assert suggestions(client, customer, product, limit=1) == [(strong.id, "birlikte_alinan")]


def test_categories_are_tried_by_lift(client, db, customer, make_category, make_product):
    home, low, high = make_category(), make_category(), make_category()
    product = make_product(home)
    in_low, in_high = make_product(low), make_product(high)
    add_category_rule(db, home, low, lift=1.5)
    add_category_rule(db, home, high, lift=3.0)

    assert [pid for pid, _ in suggestions(client, customer, product, limit=2)] == [in_high.id, in_low.id]
    assert suggestions(client, customer, product, limit=1) == [(in_high.id, "kategori")]


def test_without_rules_falls_back_to_the_related_list(client, customer, make_category, make_product):
    category = make_category()
    product = make_product(category)
    siblings = [make_product(category, name=f"Ürün {i}") for i in range(6)]

    items = suggestions(client, customer, product)
    detail = client.get(f"/catalog/products/{product.id}", headers=auth_headers(customer)).json()

    assert items == [(p.id, "kategori") for p in siblings[:4]]
    assert [pid for pid, _ in items] == [p["id"] for p in detail["related"]]


def test_only_visible_in_stock_products_are_suggested(client, db, customer, make_category, make_product):
    category, passive_category = make_category(), make_category(is_active=False)
    product = make_product(category)
    ok = make_product(category, name="Z son")
    hidden = [
        make_product(category, stock=0),
        make_product(category, is_active=False),
        make_product(passive_category),
    ]
    for target in [*hidden, ok]:
        add_rule(db, product, target, confidence=0.9 if target is not ok else 0.1)
    add_category_rule(db, category, passive_category, lift=5)

    items = suggestions(client, customer, product)

    assert items == [(ok.id, "birlikte_alinan")]
    assert product.id not in [pid for pid, _ in items]


def test_never_suggests_the_product_itself(client, db, customer, make_category, make_product, basket):
    home, garden = make_category(), make_category()
    product = make_product(home)
    other = make_product(garden)
    add_rule(db, other, product, confidence=1)  # ters yöndeki kural bu ürün için öneri değildir
    add_category_rule(db, garden, home, lift=4)
    basket(product)

    assert suggestions(client, customer, product) == []


def test_also_bought_access(client, admin, warehouse, customer, make_product):
    product = make_product()
    passive = make_product(is_active=False)

    assert also_bought(client, customer, product).status_code == 200
    assert also_bought(client, admin, product).status_code == 403
    assert also_bought(client, warehouse, product).status_code == 403
    assert client.get(f"/catalog/products/{product.id}/also-bought").status_code == 401
    missing = also_bought(client, customer, passive)
    assert missing.status_code == 404
    assert missing.json()["code"] == "PRODUCT_UNAVAILABLE"
    assert also_bought(client, customer, product, limit=0).status_code == 422
    assert also_bought(client, customer, product, limit=13).status_code == 422


def test_suggestion_has_no_cost_price(client, db, customer, make_category, make_product):
    category = make_category()
    product, other = make_product(category), make_product(category)
    add_rule(db, product, other, confidence=0.5)

    item = also_bought(client, customer, product).json()[0]

    assert "cost_price" not in item
    assert item["availability"] == "in_stock" and item["category"]["id"] == category.id


# --- Komut ---


def test_command_line_recomputes_and_reports(db, make_category, make_product, basket, monkeypatch, capsys):
    from app import associations

    category = make_category()
    a, b = make_product(category), make_product(category)
    basket(a, b)
    basket(a, b)
    basket(make_product(category))
    monkeypatch.setattr(associations, "SessionLocal", lambda: nullcontext(db))
    monkeypatch.setattr("sys.argv", ["associations", "--min-pair-count", "2"])

    assert associations.main() == 0
    assert associations.main() == 0

    rows = db.scalars(select(ProductAssociation).where(ProductAssociation.product_id.in_([a.id, b.id]))).all()
    assert len(rows) == 2
    out = capsys.readouterr().out
    assert "Ürün kuralı" in out and "Kategori kuralı" in out


@pytest.mark.parametrize("args", [["--min-pair-count", "0"], ["--min-category-pair-count", "0"], ["--min-lift", "-1"]])
def test_command_line_rejects_bad_arguments(monkeypatch, args):
    from app import associations

    monkeypatch.setattr("sys.argv", ["associations", *args])
    with pytest.raises(SystemExit):
        associations.main()


def test_percent_of_nothing():
    from app.associations import _percent

    assert _percent(1, 0) == "-"
    assert _percent(1, 4) == "%25.00"
