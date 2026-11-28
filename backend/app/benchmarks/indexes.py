"""Deney 2: sorgu indekslerinin etkisi.

0002 göçündeki indeksler kaldırılıp geri eklenerek her sorgu iki koşulda ölçülür (indeksli / indekssiz).
Her koşulda tablolara ANALYZE uygulanır; her sorgu için ilk koşu ısınma olarak atılır, ardından N kez
EXPLAIN (ANALYZE, BUFFERS) çalıştırılır. Sonuç CSV olarak standart çıktıya yazılır; ilerleme stderr'e.

İki sorgu kümesi vardır (--queries):
- uc-nokta (varsayılan): uç noktaların servis metotları gerçek parametrelerle çağrılır ve ORM'in veritabanı
  sürücüsüne gönderdiği SQL, before_cursor_execute olayıyla yakalanır. Ölçülen, bu SQL'in aynısıdır (aynı metin,
  aynı parametreler). Bir uç nokta birden fazla sorgu çalıştırıyorsa (ör. liste + toplam sayı) hepsi ölçülür;
  CSV'de `statement` sütunu sorgunun uç nokta içindeki sırasıdır. Yakalanan SQL, parametreleri yerine konmuş
  olarak --sql-out dosyasına yazılır.
- elle: 21 ve 28.11.2026 ölçümlerinde kullanılan, elle yazılmış sadeleştirilmiş SQL (eski sonuçların yeniden
  üretilebilmesi için korunur; CSV başlığı eski biçimdedir).

İndeksler göç geri alınarak değil doğrudan kaldırılır: `alembic downgrade 0001` sonraki göçleri de
(sipariş kodu dizisi) geri alacağı için. İndeksler her durumda, hata olsa bile, geri eklenir.
--only drop|create yalnızca indeksleri kaldırır ya da geri ekler; --only urls uç noktaların bu veriyle
kullanılacak HTTP isteklerini JSON olarak yazar (ikisi de HTTP ölçümü için, experiments/deney2_http.py).

Kullanım (backend konteynerinde):
    docker compose exec -T backend python -m app.benchmarks.indexes --repetitions 30 > experiments/results/deney2-v2.csv
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

from sqlalchemy import event, text
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models import OrderStatus, User, UserRole
from app.repositories.customer_repository import CustomerFilters
from app.repositories.order_repository import OrderFilters
from app.schemas.common import PageParams
from app.schemas.customer import CustomerSort
from app.schemas.dashboard import Granularity, Period
from app.schemas.report import SalesGroupBy
from app.services.customer_service import CustomerService
from app.services.dashboard_service import DashboardService
from app.services.order_service import OrderService
from app.services.product_service import ProductService
from app.services.report_service import ReportService

MIGRATION = Path(__file__).resolve().parents[2] / "migrations" / "versions" / "0002_add_query_indexes.py"
REVENUE = "('preparing', 'shipped', 'completed')"

# --queries elle: uygulamanın ürettiği sorguların sadeleştirilmiş SQL karşılıkları; parametreler verideki en son
# tarihe göre seçilir (Olist 2016-2018).
QUERIES = {
    "dashboard_ay_satisi": f"""
        SELECT coalesce(sum(total_amount), 0), count(*) FROM orders
        WHERE status IN {REVENUE} AND created_at >= :month_start AND created_at < :now""",
    "dashboard_gunluk_trend": f"""
        SELECT date_trunc('day', timezone('Europe/Istanbul', created_at)) AS d, sum(total_amount), count(*)
        FROM orders WHERE status IN {REVENUE} AND created_at >= :days_30 GROUP BY d""",
    "dashboard_en_cok_satan": f"""
        SELECT p.id, sum(oi.quantity) AS q FROM order_items oi
        JOIN orders o ON o.id = oi.order_id JOIN products p ON p.id = oi.product_id
        WHERE o.status IN {REVENUE} AND o.created_at >= :month_start
        GROUP BY p.id ORDER BY q DESC LIMIT 5""",
    "siparis_listesi_durum": """
        SELECT id FROM orders WHERE status = 'pending' ORDER BY created_at DESC, id DESC LIMIT 20""",
    "siparis_listesi_tarih": """
        SELECT id FROM orders WHERE created_at >= :days_30 AND created_at < :now
        ORDER BY created_at DESC, id DESC LIMIT 20""",
    "musteri_siparisleri": """
        SELECT id FROM orders WHERE customer_id = :customer_id ORDER BY created_at DESC, id DESC LIMIT 20""",
    "rapor_urun_bazinda": f"""
        SELECT oi.product_id, count(DISTINCT o.id), sum(oi.quantity), sum(oi.line_total)
        FROM order_items oi JOIN orders o ON o.id = oi.order_id
        WHERE o.status IN {REVENUE} AND o.created_at >= :months_3 AND o.created_at < :now
        GROUP BY oi.product_id""",
    "rapor_musteri_istatistigi": f"""
        SELECT customer_id, count(*), sum(total_amount) FILTER (WHERE status IN {REVENUE}), max(created_at)
        FROM orders GROUP BY customer_id ORDER BY 3 DESC NULLS LAST LIMIT 20""",
    "urun_satis_gecmisi": """
        SELECT o.id FROM order_items oi JOIN orders o ON o.id = oi.order_id
        WHERE oi.product_id = :product_id ORDER BY o.created_at DESC LIMIT 20""",
}

TABLES = ("products", "orders", "order_items", "order_status_history", "stock_movements")
PAGE = PageParams(page=1, page_size=20)

Scenario = Callable[[Session, dict, User], object]

# --queries uc-nokta: uç nokta adı -> (karşılık gelen HTTP isteği, uç noktanın çağırdığı servis metodu).
# HTTP karşılıkları experiments/deney2_http.py ile aynıdır; {..} alanları parameters() değerleridir.
ENDPOINTS: dict[str, tuple[str, Scenario]] = {
    "dashboard_ozet": (
        "GET /dashboard/summary",
        lambda db, p, admin: DashboardService(db, now=p["now"]).summary(),
    ),
    "dashboard_gunluk_trend": (
        "GET /dashboard/sales-trend?granularity=day",
        lambda db, p, admin: DashboardService(db, now=p["now"]).sales_trend(Granularity.DAY),
    ),
    "dashboard_en_cok_satan": (
        "GET /dashboard/top-products?period=month&limit=5",
        lambda db, p, admin: DashboardService(db, now=p["now"]).top_products(Period.MONTH, 5),
    ),
    "siparis_listesi": (
        "GET /orders?page_size=20",
        lambda db, p, admin: OrderService(db).list(admin, PAGE, OrderFilters()),
    ),
    "siparis_listesi_durum": (
        "GET /orders?status=pending&page_size=20",
        lambda db, p, admin: OrderService(db).list(admin, PAGE, OrderFilters(statuses=[OrderStatus.PENDING])),
    ),
    "siparis_listesi_tarih": (
        "GET /orders?from={days_30}&to={now}&page_size=20",
        lambda db, p, admin: OrderService(db).list(admin, PAGE, OrderFilters(date_from=p["days_30"], date_to=p["now"])),
    ),
    "musteri_siparisleri": (
        "GET /customers/{customer_id}/orders?page_size=20",
        lambda db, p, admin: CustomerService(db).orders(p["customer_id"], PAGE, OrderFilters()),
    ),
    "musteri_listesi_harcama": (
        "GET /customers?sort=-total_spent&page_size=20",
        lambda db, p, admin: CustomerService(db).list(
            PAGE, CustomerFilters(), sort=CustomerSort.TOTAL_SPENT, descending=True
        ),
    ),
    "rapor_urun_bazinda": (
        "GET /reports/sales?from={report_from}&to={report_to}&group_by=product",
        lambda db, p, admin: ReportService(db).sales(p["report_from"], p["report_to"], SalesGroupBy.PRODUCT),
    ),
    "urun_detayi": (
        "GET /products/{product_id}",
        lambda db, p, admin: ProductService(db).detail(admin, p["product_id"]),
    ),
    "urun_stok_hareketleri": (
        "GET /products/{product_id}/movements?page_size=20",
        lambda db, p, admin: ProductService(db).movements(
            p["product_id"], PAGE, movement_type=None, date_from=None, date_to=None
        ),
    ),
}


@dataclass
class Captured:
    endpoint: str
    statement: int
    sql: str
    parameters: object


def endpoint_request(name: str, params: dict) -> str:
    """Uç noktanın HTTP karşılığı; tarih parametreleri ISO biçiminde ve URL kodlu."""

    def encoded(value) -> str:
        if isinstance(value, datetime):
            return quote(value.isoformat(timespec="seconds"))
        if isinstance(value, date):
            return value.isoformat()
        return quote(str(value))

    return ENDPOINTS[name][0].format(**{key: encoded(value) for key, value in params.items()})


def load_indexes() -> list[tuple[str, str, list[str]]]:
    spec = importlib.util.spec_from_file_location("migration_0002", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module.INDEXES


def drop_indexes(conn: Connection, indexes) -> None:
    for name, _, _ in indexes:
        conn.execute(text(f'DROP INDEX IF EXISTS "{name}"'))


def create_indexes(conn: Connection, indexes) -> None:
    for name, table, columns in indexes:
        conn.execute(text(f'CREATE INDEX IF NOT EXISTS "{name}" ON {table} ({", ".join(columns)})'))


def parameters(conn: Connection) -> dict:
    now = conn.scalar(text("SELECT max(created_at) FROM orders")) or datetime.now().astimezone()
    customer_id = conn.scalar(
        text("SELECT customer_id FROM orders GROUP BY customer_id ORDER BY count(*) DESC LIMIT 1")
    )
    product_id = conn.scalar(
        text("SELECT product_id FROM order_items GROUP BY product_id ORDER BY count(*) DESC LIMIT 1")
    )
    return {
        "now": now,
        "month_start": now.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        "days_30": now - timedelta(days=30),
        "months_3": now - timedelta(days=90),
        # Rapor uç noktası iki ucu dahil tarih alır; elle kümesindeki 90 günlük aralığın karşılığı
        "report_from": (now - timedelta(days=89)).date(),
        "report_to": now.date(),
        "customer_id": customer_id or 0,
        "product_id": product_id or 0,
    }


@contextmanager
def recording(conn: Connection) -> Iterator[list[tuple[str, object]]]:
    """Bağlantının sürücüye gönderdiği (SQL, parametreler) çiftlerini sırayla toplar."""
    statements: list[tuple[str, object]] = []

    def listener(_conn, _cursor, statement, params, _context, _executemany):
        statements.append((statement, params))

    event.listen(conn, "before_cursor_execute", listener)
    try:
        yield statements
    finally:
        event.remove(conn, "before_cursor_execute", listener)


def capture(db: Session, params: dict, endpoints: dict[str, tuple[str, Scenario]] = ENDPOINTS) -> list[Captured]:
    """Her uç noktanın servis metodunu çağırır ve çalıştırdığı SELECT sorgularını sırayla yakalar.

    Çağrılan metotlar yalnızca okuma yapar. Yetki denetimi (kullanıcı sorgusu) uç noktanın değil kimlik
    doğrulamanın işidir ve ölçüme girmez; servislere veritabanına yazılmayan geçici bir yönetici verilir.
    """
    admin = User(role=UserRole.ADMIN)
    captured: list[Captured] = []
    conn = db.connection()
    for name, (_, scenario) in endpoints.items():
        with recording(conn) as statements:
            scenario(db, params, admin)
        selects = [(sql, p) for sql, p in statements if sql.lstrip().upper().startswith(("SELECT", "WITH"))]
        captured += [Captured(name, i, sql, p) for i, (sql, p) in enumerate(selects, start=1)]
        db.expunge_all()  # sonraki uç nokta nesneleri yeniden yüklesin (her istek yeni oturumla çalışır)
    return captured


def literal_sql(conn: Connection, item: Captured) -> str:
    """Parametreleri yerine konmuş SQL (okumak için; ölçümde parametreler sürücüye ayrı gider)."""
    import psycopg

    return psycopg.ClientCursor(conn.connection.dbapi_connection).mogrify(item.sql, item.parameters)


def write_sql(conn: Connection, captured: list[Captured], params: dict, path: Path) -> None:
    lines = [
        "-- Deney 2: uç noktaların servis katmanı üzerinden ORM'in ürettiği sorgular.",
        "-- before_cursor_execute ile yakalandı; ölçülen SQL budur (parametreler burada okunabilirlik için yerinde).",
        f"-- Parametreler: {', '.join(f'{k}={v}' for k, v in params.items())}",
    ]
    for item in captured:
        if item.statement == 1:
            lines += ["", f"-- ===== {item.endpoint}: {endpoint_request(item.endpoint, params)}"]
        lines += [f"-- [{item.endpoint} #{item.statement}]", literal_sql(conn, item).strip() + ";"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _plan_numbers(plan) -> tuple[float, float, int, int]:
    root = (json.loads(plan) if isinstance(plan, str) else plan)[0]
    buffers = root["Plan"]
    return (
        root["Execution Time"],
        root["Planning Time"],
        buffers.get("Shared Hit Blocks", 0),
        buffers.get("Shared Read Blocks", 0),
    )


def explain(conn: Connection, sql: str, params: dict) -> tuple[float, float, int, int]:
    return _plan_numbers(conn.scalar(text(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}"), params))


def explain_captured(conn: Connection, item: Captured) -> tuple[float, float, int, int]:
    """Yakalanan SQL'i ORM'in kullandığı sürücü imleciyle ve aynı parametrelerle EXPLAIN eder."""
    cursor = conn.connection.dbapi_connection.cursor()
    try:
        cursor.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {item.sql}", item.parameters)
        return _plan_numbers(cursor.fetchone()[0])
    finally:
        cursor.close()


def measure(conn: Connection, condition: str, repetitions: int, params: dict, writer, log) -> None:
    for table in TABLES:
        conn.execute(text(f"ANALYZE {table}"))
    for name, sql in QUERIES.items():
        explain(conn, sql, params)  # ısınma
        for repetition in range(1, repetitions + 1):
            execution, planning, hit, read = explain(conn, sql, params)
            writer.writerow([condition, name, repetition, round(execution, 3), round(planning, 3), hit, read])
        log(f"{condition:<10} {name}")


def measure_captured(conn: Connection, condition: str, repetitions: int, captured: list[Captured], writer, log) -> None:
    """Uç nokta başına önce tüm sorgular bir kez (ısınma), sonra her tekrarda istekteki sırayla hepsi."""
    conn.execute(text("ANALYZE"))  # uç noktalar müşteri, kategori ve talep tablolarını da okur
    for name in dict.fromkeys(item.endpoint for item in captured):
        items = [item for item in captured if item.endpoint == name]
        for item in items:
            explain_captured(conn, item)  # ısınma
        for repetition in range(1, repetitions + 1):
            for item in items:
                execution, planning, hit, read = explain_captured(conn, item)
                writer.writerow(
                    [condition, name, item.statement, repetition, round(execution, 3), round(planning, 3), hit, read]
                )
        log(f"{condition:<10} {name} ({len(items)} sorgu)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Deney 2: indeksli ve indekssiz sorgu süreleri")
    parser.add_argument("--repetitions", type=int, default=30)
    parser.add_argument(
        "--queries",
        choices=("uc-nokta", "elle"),
        default="uc-nokta",
        help="uc-nokta: servislerin ürettiği SQL (varsayılan); elle: 28.11.2026 ölçümündeki sadeleştirilmiş SQL",
    )
    parser.add_argument("--sql-out", type=Path, help="uc-nokta: yakalanan SQL'in yazılacağı dosya")
    parser.add_argument(
        "--only",
        choices=("drop", "create", "urls"),
        help="ölçmeden yalnızca indeksleri kaldır / geri ekle ya da uç noktaların HTTP isteklerini yaz",
    )
    args = parser.parse_args()

    def log(message: str) -> None:
        print(message, file=sys.stderr, flush=True)

    indexes = load_indexes()
    if args.only == "urls":
        with engine.connect() as conn:
            params = parameters(conn)
        print(json.dumps({name: endpoint_request(name, params) for name in ENDPOINTS}, ensure_ascii=False))
        return 0
    if args.only:
        with engine.connect() as conn:
            conn = conn.execution_options(isolation_level="AUTOCOMMIT")
            (drop_indexes if args.only == "drop" else create_indexes)(conn, indexes)
            conn.execute(text("ANALYZE"))
        log("İndeksler kaldırıldı." if args.only == "drop" else "İndeksler geri eklendi.")
        return 0

    writer = csv.writer(sys.stdout)
    header = ["condition", "query", "repetition", "execution_ms", "planning_ms", "shared_hit", "shared_read"]
    if args.queries == "uc-nokta":
        header.insert(2, "statement")
    writer.writerow(header)
    with engine.connect() as conn:
        conn = conn.execution_options(isolation_level="AUTOCOMMIT")
        counts = conn.execute(text("SELECT (SELECT count(*) FROM orders), (SELECT count(*) FROM order_items)")).one()
        log(f"Veri: {counts[0]} sipariş, {counts[1]} sipariş kalemi")
        params = parameters(conn)
        captured: list[Captured] = []
        if args.queries == "uc-nokta":
            if not params["customer_id"]:
                log("Uç nokta sorguları için sipariş verisi gerekli (seed / Olist).")
                return 1
            with Session(bind=engine) as db:
                captured = capture(db, params)
                db.rollback()
            log(f"{len(captured)} sorgu yakalandı ({len(ENDPOINTS)} uç nokta).")
            if args.sql_out:
                write_sql(conn, captured, params, args.sql_out)
                log(f"SQL: {args.sql_out}")

        def run(condition: str) -> None:
            if args.queries == "uc-nokta":
                measure_captured(conn, condition, args.repetitions, captured, writer, log)
            else:
                measure(conn, condition, args.repetitions, params, writer, log)

        try:
            create_indexes(conn, indexes)
            run("indeksli")
            drop_indexes(conn, indexes)
            run("indekssiz")
        finally:
            create_indexes(conn, indexes)
            conn.execute(text("ANALYZE"))
            log("İndeksler geri eklendi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
