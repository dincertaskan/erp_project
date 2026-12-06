"""Deney 1: eşzamanlı sipariş onayında stok kilidi stratejilerinin karşılaştırılması.

Her koşuda API üzerinden stoğu K olan bir ürün ve bu üründen 1'er adetlik N "Onay Bekliyor" sipariş
oluşturulur; N onay isteği aynı anda gönderilir. Ölçülenler: onaylanan sipariş sayısı, fazla satış
(onaylanan - K), son stok, kayıp güncelleme (stoktan düşmesi gereken ile düşen arasındaki fark),
başarısız istek oranı, ortalama ve p95 yanıt süresi; ayrıca yalnızca başarılı onayların ortalama ve p95
süresi ile saniyede başarılı onay sayısı. Sonuçlar CSV'ye eklenir.

Sunucu stratejisi STOCK_STRATEGY ortam değişkeniyle seçilir; --restart verilirse betik backend
konteynerini strateji değiştikçe yeniden başlatır. Docker Compose komutları --compose-dir klasöründe
(varsayılan: bu deponun kökü) çalışır; betik bir git worktree'den çalıştırılsa da ana projenin
konteynerleri kullanılır (Compose proje adı ve .env o klasörden gelir).

Koşullar (strateji × eşzamanlılık) tohumlu (--seed) rastgele sırayla çalışır. Her koşul --warmup kadar
ısınma koşusuyla başlar; bunlar CSV'ye warmup=1 olarak yazılır ve analizde çıkarılır. Tohum ve koşulun
sırası (condition_order) her satırda saklanır.

Örnek:
    python deney1.py --strategies none,pessimistic,optimistic --concurrency 10,50,100 --repetitions 30 --restart
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import os
import random
import statistics
import subprocess
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

import httpx
import numpy as np

ROOT = Path(__file__).resolve().parent
CUSTOMER_EMAIL_PREFIX = "deney1-musteri-"
PREPARE_PARALLEL = 20
FIELDS = [
    "timestamp",
    "strategy",
    "workers",
    "pool",
    "concurrency",
    "initial_stock",
    "repetition",
    "approved",
    "insufficient",
    "other_errors",
    "final_stock",
    "oversell",
    "lost_updates",
    "mean_ms",
    "p95_ms",
    "failure_rate",
    "ok_mean_ms",
    "ok_p95_ms",
    "duration_ms",
    "ok_per_s",
    "warmup",
    "seed",
    "condition_order",
]
# docker compose komutlarının çalıştığı klasör; main() --compose-dir ile değiştirir.
COMPOSE_DIR = ROOT.parent


def p95(values: list[float]) -> float:
    """Doğrusal enterpolasyonlu 95. yüzdelik (numpy.percentile, linear).

    results/deney1.csv bu değişiklikten önce üretildi: orada sıralı listedeki round(0,95·N)'inci değer
    kullanılmıştı (N=10'da maksimum).
    """
    return float(np.percentile(values, 95)) if values else 0.0


class Api:
    def __init__(self, base_url: str, email: str, password: str):
        self.base_url = base_url.rstrip("/")
        self.email, self.password = email, password
        self.headers: dict[str, str] = {}

    def login(self) -> None:
        response = httpx.post(f"{self.base_url}/auth/login", json={"email": self.email, "password": self.password})
        response.raise_for_status()
        self.headers = {"Authorization": f"Bearer {response.json()['access_token']}"}

    def request(self, method: str, path: str, **kwargs) -> dict:
        response = httpx.request(method, f"{self.base_url}{path}", headers=self.headers, timeout=30, **kwargs)
        response.raise_for_status()
        return response.json()

    def category_id(self) -> int:
        for category in self.request("GET", "/categories", params={"search": "Deney 1"}):
            if category["name"] == "Deney 1":
                return category["id"]
        return self.request("POST", "/categories", json={"name": "Deney 1", "color": "#4B5563"})["id"]

    def customer_ids(self, count: int) -> list[int]:
        """Deney müşterileri: her sipariş ayrı bir müşteriye ait olur, yoksa oluşturulur.

        Onay, müşterinin önceden hesaplanmış istatistiklerini (PBI-11) güncellerken müşteri satırını kilitler.
        Bütün siparişler tek müşteriye ait olsaydı onaylar ürün kilidinden önce bu kilitte sıraya girer ve deney
        stok stratejisini değil müşteri kilidini ölçerdi. Gerçekte eşzamanlı onaylar farklı müşterilerindir.
        """
        found = self.request("GET", "/customers", params={"search": CUSTOMER_EMAIL_PREFIX, "page_size": 100})["items"]
        ids = {c["email"]: c["id"] for c in found if c["email"].startswith(CUSTOMER_EMAIL_PREFIX)}
        for i in range(1, count + 1):
            email = f"{CUSTOMER_EMAIL_PREFIX}{i:03d}@example.com"
            if email not in ids:
                ids[email] = self.request(
                    "POST", "/customers", json={"full_name": f"Deney Müşterisi {i:03d}", "email": email}
                )["id"]
        return [ids[f"{CUSTOMER_EMAIL_PREFIX}{i:03d}@example.com"] for i in range(1, count + 1)]

    def prepare(self, category_id: int, customer_ids: list[int], stock: int, orders: int) -> tuple[int, list[int]]:
        product = self.request(
            "POST",
            "/products",
            json={
                "name": f"Deney ürünü {uuid.uuid4().hex[:8]}",
                "category_id": category_id,
                "sale_price": "10.00",
                "cost_price": "5.00",
                "initial_stock": stock,
                "min_stock": 0,
            },
        )
        order_ids = asyncio.run(self._create_orders(product["id"], customer_ids[:orders]))
        return product["id"], order_ids

    async def _create_orders(self, product_id: int, customer_ids: list[int]) -> list[int]:
        """Hazırlık: her müşteriye bir sipariş, PREPARE_PARALLEL'lik gruplar halinde paralel (ölçüme dahil değil)."""
        limit = asyncio.Semaphore(PREPARE_PARALLEL)
        async with httpx.AsyncClient(base_url=self.base_url, headers=self.headers, timeout=60) as client:

            async def create(customer_id: int) -> int:
                payload = {
                    "customer_id": customer_id,
                    "items": [{"product_id": product_id, "quantity": 1}],
                    "payment_method": "credit_card",
                    "shipping_address": "Deney adresi",
                }
                async with limit:
                    response = await client.post("/orders", json=payload)
                    response.raise_for_status()
                    return response.json()["id"]

            return list(await asyncio.gather(*(create(customer_id) for customer_id in customer_ids)))

    async def approve_all(self, order_ids: list[int]) -> tuple[list[tuple[int, str, float]], float]:
        """Tüm onay isteklerini aynı anda gönderir; [(durum kodu, hata kodu, süre ms)] ve toplam süre (ms) döner."""
        limits = httpx.Limits(max_connections=len(order_ids), max_keepalive_connections=len(order_ids))
        async with httpx.AsyncClient(base_url=self.base_url, headers=self.headers, timeout=60, limits=limits) as client:
            start = asyncio.Event()

            async def approve(order_id: int) -> tuple[int, str, float]:
                await start.wait()
                began = time.perf_counter()
                response = await client.post(f"/orders/{order_id}/approve")
                elapsed = (time.perf_counter() - began) * 1000
                code = ""
                if response.status_code >= 400:
                    try:
                        code = response.json().get("code", "")
                    except ValueError:  # JSON olmayan hata yanıtı (ör. işlenmemiş sunucu hatası)
                        code = f"HTTP_{response.status_code}"
                return response.status_code, code, elapsed

            tasks = [asyncio.create_task(approve(order_id)) for order_id in order_ids]
            await asyncio.sleep(0.2)  # tüm bağlantılar hazır olsun, sonra hepsi birlikte
            began = time.perf_counter()
            start.set()
            results = await asyncio.gather(*tasks)
            return results, (time.perf_counter() - began) * 1000


def compose(*args: str, **kwargs) -> subprocess.CompletedProcess:
    """docker compose komutunu COMPOSE_DIR'de çalıştırır."""
    return subprocess.run(["docker", "compose", *args], cwd=COMPOSE_DIR, **kwargs)


def restart_backend(
    strategy: str, workers: int, base_url: str, database: str | None = None, pool: tuple[int, int] = (5, 10)
) -> None:
    env = {
        **os.environ,
        "STOCK_STRATEGY": strategy,
        "UVICORN_WORKERS": str(workers),
        "DB_POOL_SIZE": str(pool[0]),
        "DB_MAX_OVERFLOW": str(pool[1]),
    }
    if database:
        env["POSTGRES_DB"] = database
    else:
        env.pop("POSTGRES_DB", None)
    # --no-deps: POSTGRES_DB değişince Compose db konteynerini de yeniden oluşturmasın (aynı sunucuyu kullanan
    # başka işlemlerin bağlantıları kopardı); yalnızca backend'in DATABASE_URL'i değişir.
    compose("up", "-d", "--no-deps", "backend", check=True, env=env)
    for _ in range(60):
        try:
            if httpx.get(f"{base_url}/health", timeout=2).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(1)
    raise SystemExit("Backend 60 saniyede hazır olmadı.")


def create_database(database: str) -> None:
    """Ayrı deney veritabanı yoksa oluşturur; göçleri backend açılışta uygular."""
    user = os.environ.get("POSTGRES_USER", "erp")
    query = f"SELECT 1 FROM pg_database WHERE datname = '{database}'"
    psql = ("exec", "-T", "db", "psql", "-U", user, "-d", "postgres", "-tAc", query)
    found = compose(*psql, capture_output=True, text=True, check=True).stdout.strip()
    if found != "1":
        compose("exec", "-T", "db", "createdb", "-U", user, database, check=True)


def seed(password: str) -> None:
    """Demo hesaplar ve ürünler (tekrar çalıştırılabilir)."""
    compose("exec", "-T", "-e", f"SEED_PASSWORD={password}", "backend", "python", "-m", "app.seed", check=True)


def condition_plan(strategies: list[str], levels: list[int], seed_value: int) -> list[tuple[str, int]]:
    """Strateji × eşzamanlılık koşullarının tohumlu rastgele sırası (tam rastgeleleştirme)."""
    conditions = [(strategy, concurrency) for strategy in strategies for concurrency in levels]
    random.Random(seed_value).shuffle(conditions)
    return conditions


def main() -> None:
    global COMPOSE_DIR
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default=os.environ.get("ERP_API", "http://localhost:8000"))
    parser.add_argument("--email", default=os.environ.get("ERP_EMAIL", "yonetici@example.com"))
    parser.add_argument("--password", default=os.environ.get("ERP_PASSWORD"), help="ya da ERP_PASSWORD")
    parser.add_argument("--strategies", default="pessimistic", help="virgülle: none,pessimistic,optimistic")
    parser.add_argument("--concurrency", default="10", help="virgülle eşzamanlı istek sayıları")
    parser.add_argument("--stock", type=float, default=0.5, help="başlangıç stoğu: tam sayı ya da N'ye oran (0.5)")
    parser.add_argument("--repetitions", type=int, default=1, help="koşul başına ölçülen koşu (ısınma hariç)")
    parser.add_argument("--warmup", type=int, default=2, help="her koşulun başındaki ısınma koşusu (warmup=1)")
    parser.add_argument("--seed", type=int, help="koşul sırası için tohum (verilmezse üretilir; CSV'ye yazılır)")
    parser.add_argument("--workers", type=int, default=4, help="--restart ile uvicorn worker sayısı")
    parser.add_argument("--restart", action="store_true", help="strateji değiştikçe backend'i yeniden başlat")
    parser.add_argument("--pool-size", type=int, default=10, help="--restart ile worker başına DB havuzu")
    parser.add_argument("--max-overflow", type=int, default=12, help="--restart ile worker başına havuz taşması")
    parser.add_argument("--database", help="--restart ile ayrı deney veritabanı (ör. erp_deney); demo verisi kirlenmez")
    parser.add_argument(
        "--compose-dir",
        type=Path,
        default=Path(os.environ.get("ERP_COMPOSE_DIR", ROOT.parent)),
        help="docker compose klasörü (ana proje; worktree'den çalışırken gerekli) ya da ERP_COMPOSE_DIR",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "results" / "deney1-v2.csv",
        help="results/deney1.csv eski sütunlarla (ısınmasız, sabit sıra) üretildi; yeni koşular ayrı dosyaya",
    )
    args = parser.parse_args()
    if not args.password:
        raise SystemExit("Yönetici şifresini --password ya da ERP_PASSWORD ile verin.")
    if args.database and not args.restart:
        raise SystemExit("--database yalnızca --restart ile kullanılabilir.")
    COMPOSE_DIR = args.compose_dir.resolve()
    if args.restart and not (COMPOSE_DIR / "docker-compose.yml").exists():
        raise SystemExit(f"{COMPOSE_DIR} içinde docker-compose.yml yok; --compose-dir verin.")
    if args.seed is None:
        args.seed = random.SystemRandom().randrange(1, 1_000_000)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    new_file = not args.out.exists()
    if not new_file:
        with args.out.open(encoding="utf-8") as existing:
            header = existing.readline().strip().split(",")
        if header != FIELDS:
            raise SystemExit(f"{args.out} farklı sütunlarla üretilmiş; yeni bir dosya verin (--out).")
    with args.out.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        try:
            if args.database:
                create_database(args.database)
            run_all(args, writer, handle)
        finally:
            if args.restart:
                # Sunucu deney stratejisinde kalmasın.
                restart_backend("pessimistic", 1, args.base_url)


def run_all(args, writer, handle) -> None:
    plan = condition_plan(args.strategies.split(","), [int(c) for c in args.concurrency.split(",")], args.seed)
    print(f"Tohum {args.seed}; koşul sırası: " + ", ".join(f"{s}/N={n}" for s, n in plan), flush=True)
    current = None
    for order, (strategy, concurrency) in enumerate(plan, start=1):
        if strategy != current:
            if args.restart:
                pool = (args.pool_size, args.max_overflow)
                restart_backend(strategy, args.workers, args.base_url, args.database, pool)
                if args.database:
                    seed(args.password)
            api = Api(args.base_url, args.email, args.password)
            api.login()
            category_id = api.category_id()
            customer_ids = api.customer_ids(max(int(c) for c in args.concurrency.split(",")))
            current = strategy
        stock = int(args.stock) if args.stock >= 1 else max(1, int(concurrency * args.stock))
        runs = [(1, i) for i in range(1, args.warmup + 1)] + [(0, i) for i in range(1, args.repetitions + 1)]
        for warmup, repetition in runs:
            product_id, order_ids = api.prepare(category_id, customer_ids, stock, concurrency)
            results, duration_ms = asyncio.run(api.approve_all(order_ids))
            final_stock = api.request("GET", f"/products/{product_id}")["stock"]
            approved = sum(1 for status, _, _ in results if status == 200)
            insufficient = sum(1 for _, code, _ in results if code == "INSUFFICIENT_STOCK")
            latencies = [elapsed for _, _, elapsed in results]
            ok_latencies = [elapsed for status, _, elapsed in results if status == 200]
            row = {
                "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
                "strategy": strategy,
                "workers": args.workers if args.restart else "",
                "pool": f"{args.pool_size}+{args.max_overflow}" if args.restart else "",
                "concurrency": concurrency,
                "initial_stock": stock,
                # Isınma koşuları ayrı numaralanır (warmup=1, 1..--warmup); ölçülen koşular 1..--repetitions
                "repetition": repetition,
                "approved": approved,
                "insufficient": insufficient,
                "other_errors": len(results) - approved - insufficient,
                "final_stock": final_stock,
                "oversell": max(0, approved - stock),
                # Onaylanan satışların stoğa yansımayan kısmı (kilitsiz modda kayıp güncelleme)
                "lost_updates": final_stock - (stock - approved),
                "mean_ms": round(statistics.fmean(latencies), 2),
                "p95_ms": round(p95(latencies), 2),
                "failure_rate": round((len(results) - approved - insufficient) / len(results), 4),
                # Yalnızca başarılı onaylar: stratejiler reddettikleri istek oranında farklılaştığı için
                "ok_mean_ms": round(statistics.fmean(ok_latencies), 2) if ok_latencies else "",
                "ok_p95_ms": round(p95(ok_latencies), 2) if ok_latencies else "",
                "duration_ms": round(duration_ms, 2),
                "ok_per_s": round(approved / (duration_ms / 1000), 2),
                "warmup": warmup,
                "seed": args.seed,
                "condition_order": order,
            }
            writer.writerow(row)
            handle.flush()
            label = "ısınma" if warmup else "#"
            print(
                f"{strategy:<12} N={concurrency:<4} {label}{repetition:<3} onay={approved:<4} "
                f"fazla={row['oversell']:<4} stok={final_stock:<4} p95={row['p95_ms']} ms "
                f"ok_p95={row['ok_p95_ms']} ms ok/s={row['ok_per_s']}",
                flush=True,
            )


if __name__ == "__main__":
    main()
