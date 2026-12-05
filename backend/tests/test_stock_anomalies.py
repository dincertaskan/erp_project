from datetime import UTC, datetime, timedelta

from app.core.clock import as_business_time
from app.domain.stock_anomaly import (
    MovementSample,
    run_synthetic_benchmark,
    score_movements,
)
from app.models import StockMovement, StockMovementType
from tests.conftest import auth_headers


def test_domain_scores_quantity_and_off_hours_anomalies():
    base = datetime(2026, 11, 10, 0, 0)
    samples: list[MovementSample] = []

    for i in range(1, 11):
        samples.append(
            MovementSample(
                id=i,
                product_id=1,
                movement_type=StockMovementType.OUT,
                quantity=3 + (i % 3),
                previous_stock=100,
                created_at=as_business_time(base + timedelta(days=i, hours=10 + (i % 6))),
            )
        )

    # Giris hareketi anomali olarak isaretlenmemeli
    samples.append(
        MovementSample(
            id=11,
            product_id=1,
            movement_type=StockMovementType.IN,
            quantity=500,
            previous_stock=50,
            created_at=as_business_time(base + timedelta(days=11, hours=3)),
        )
    )
    # Mesai icinde asiri miktar cikisi
    samples.append(
        MovementSample(
            id=12,
            product_id=1,
            movement_type=StockMovementType.OUT,
            quantity=60,
            previous_stock=80,
            created_at=as_business_time(base + timedelta(days=12, hours=14)),
        )
    )
    # Normal miktarda ama gece 03:00 cikisi
    samples.append(
        MovementSample(
            id=13,
            product_id=1,
            movement_type=StockMovementType.OUT,
            quantity=4,
            previous_stock=100,
            created_at=as_business_time(base + timedelta(days=13, hours=3)),
        )
    )

    scores = score_movements(samples)

    assert all(not scores[i].is_anomaly for i in range(1, 11))
    assert scores[11].score == 0.0
    assert scores[11].is_anomaly is False

    assert scores[12].is_anomaly is True
    assert scores[12].score >= 0.5
    assert "unexpected_quantity" in scores[12].reasons

    assert scores[13].is_anomaly is True
    assert scores[13].score >= 0.5
    assert "off_hours" in scores[13].reasons


def test_synthetic_benchmark_reports_high_recall():
    report = run_synthetic_benchmark(seed=42)

    assert report.injected_count == 30
    assert report.recall >= 0.90
    assert report.precision >= 0.85
    assert report.f1_score >= 0.88
    assert set(report.by_category.keys()) == {"combined", "off_hours", "unexpected_quantity"}
    for category in report.by_category.values():
        assert category.recall >= 0.90


def test_anomalies_endpoints_require_admin(client, admin, warehouse, customer):
    for path in ("/stock/anomalies", "/stock/anomalies/benchmark"):
        assert client.get(path).status_code == 401
        assert client.get(path, headers=auth_headers(customer)).status_code == 403
        assert client.get(path, headers=auth_headers(warehouse)).status_code == 403
        assert client.get(path, headers=auth_headers(admin)).status_code == 200


def test_anomalies_endpoint_detects_quantity_and_off_hours(client, db, admin, warehouse, make_product):
    product = make_product(stock=200, min_stock=5)
    base = datetime(2026, 11, 1, 0, 0)

    # 8 adet normal mesai ici cikis
    for i in range(8):
        db.add(
            StockMovement(
                product_id=product.id,
                user_id=warehouse.id,
                movement_type=StockMovementType.OUT,
                quantity=3 + (i % 3),
                previous_stock=200,
                new_stock=195,
                description="Normal cikis",
                created_at=as_business_time(base + timedelta(days=i, hours=11 + (i % 5))),
            )
        )

    huge_movement = StockMovement(
        product_id=product.id,
        user_id=warehouse.id,
        movement_type=StockMovementType.OUT,
        quantity=80,
        previous_stock=100,
        new_stock=20,
        description="Supheli toplu cikis",
        created_at=as_business_time(base + timedelta(days=10, hours=14)),
    )
    night_movement = StockMovement(
        product_id=product.id,
        user_id=warehouse.id,
        movement_type=StockMovementType.OUT,
        quantity=4,
        previous_stock=100,
        new_stock=96,
        description="Gece yarisi cikisi",
        created_at=as_business_time(base + timedelta(days=11, hours=3)),
    )
    db.add_all([huge_movement, night_movement])
    db.flush()

    resp = client.get(f"/stock/anomalies?product_id={product.id}", headers=auth_headers(admin))
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2

    by_id = {item["movement_id"]: item for item in body["items"]}
    assert set(by_id.keys()) == {huge_movement.id, night_movement.id}
    assert "unexpected_quantity" in by_id[huge_movement.id]["reasons"]
    assert "off_hours" in by_id[night_movement.id]["reasons"]
    assert by_id[huge_movement.id]["score"] >= 0.5
    assert by_id[night_movement.id]["score"] >= 0.5

    # only_anomalies=false ile tum hareketlerin skoru doner
    all_resp = client.get(
        f"/stock/anomalies?product_id={product.id}&only_anomalies=false",
        headers=auth_headers(admin),
    )
    assert all_resp.status_code == 200
    assert all_resp.json()["total"] == 10


def test_benchmark_endpoint_returns_detection_metrics(client, admin):
    resp = client.get("/stock/anomalies/benchmark?seed=42", headers=auth_headers(admin))
    assert resp.status_code == 200
    body = resp.json()

    assert body["injected_count"] == 30
    assert body["recall"] >= 0.90
    assert body["precision"] >= 0.85
    assert body["f1_score"] >= 0.88
    assert set(body["by_category"].keys()) == {"combined", "off_hours", "unexpected_quantity"}


def test_utc_timestamp_converted_to_istanbul_time():
    # 06:30 UTC == 09:30 Istanbul (mesai ici), 00:00 UTC == 03:00 Istanbul (gece)
    samples = [
        MovementSample(
            id=1,
            product_id=1,
            movement_type=StockMovementType.OUT,
            quantity=5,
            previous_stock=100,
            created_at=datetime(2026, 11, 15, 6, 30, tzinfo=UTC),
        ),
        MovementSample(
            id=2,
            product_id=1,
            movement_type=StockMovementType.OUT,
            quantity=5,
            previous_stock=100,
            created_at=datetime(2026, 11, 15, 0, 0, tzinfo=UTC),
        ),
    ]
    scores = score_movements(samples)
    assert scores[1].local_hour == 9
    assert scores[1].is_anomaly is False
    assert scores[2].local_hour == 3
    assert scores[2].is_anomaly is True
    assert "off_hours" in scores[2].reasons


def _out(i: int, quantity: int, day: int, hour: int = 12) -> MovementSample:
    return MovementSample(
        id=i,
        product_id=1,
        movement_type=StockMovementType.OUT,
        quantity=quantity,
        previous_stock=1000,
        created_at=as_business_time(datetime(2026, 11, 1) + timedelta(days=day, hours=hour)),
    )


def test_baseline_uses_only_earlier_movements():
    normal = [_out(i, 3 + i % 3, day=i) for i in range(1, 11)]
    first_big = _out(11, 60, day=11)
    # Sonradan gelen çok sayıda büyük çıkış, ilk büyük çıkışın skorunu değiştirmemeli
    later_big = [_out(100 + i, 60, day=12 + i) for i in range(15)]

    alone = score_movements([*normal, first_big])[11]
    with_future = score_movements([*later_big, first_big, *normal])[11]

    assert alone == with_future
    assert with_future.is_anomaly is True
    assert "unexpected_quantity" in with_future.reasons


def test_movement_is_not_part_of_its_own_baseline():
    # Geçmişi min_history'den kısa olan üründe miktar sinyali yok; ilk hareket kendisiyle kıyaslanmaz
    scores = score_movements([_out(1, 500, day=1), *[_out(i, 4, day=i) for i in range(2, 6)]])
    assert scores[1].z_score is None
    assert scores[1].quantity_score == 0.0

