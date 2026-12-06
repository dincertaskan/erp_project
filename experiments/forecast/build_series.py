"""Kategori bazında haftalık satış serisinin hazırlanması."""

import argparse
import subprocess
from io import StringIO
from pathlib import Path

import pandas as pd

OUTPUT = Path(__file__).resolve().parent / "series.parquet"
# docker compose komutu, nereden çalıştırılırsa çalıştırılsın projenin kök klasöründe çalışır.
PROJECT_DIR = Path(__file__).resolve().parents[2]
# Bütün kategorilerde satışın olmadığı en uzun ara (Olist 2016 sonunda ~10 hafta boştur). Daha uzunsa kaynakların tarihleri örtüşmüyordur
# (ör. Olist 2016-2018, uygulama siparişleri bugün); Olist verisi --shift-to-today ile aktarılmalıdır.
MAX_GAP_WEEKS = 26
# Sondaki eksik haftalar: veri bir haftanın ortasında biter ya da bitişe doğru seyrelir (Olist 2018 Ağustos sonu).
# Verinin bittiği gün: sondaki, önceki 28 günün medyanının yarısından az siparişi olan günler atıldıktan sonraki son gün.
# Bu günden sonra kapanan haftalar eksiktir. Ek olarak, toplamı önceki 8 haftanın medyanının yarısından az olan son hafta atılır.
DAILY_WINDOW = 28
INCOMPLETE_WINDOW = 8
INCOMPLETE_RATIO = 0.5
# Kural bundan fazla hafta silmek isterse veri bozuk demektir; sessizce kısaltmak yerine durulur.
MAX_DROPPED_WEEKS = 4

SQL = """
SELECT
    c.id AS category_id,
    c.name AS category_name,
    DATE_TRUNC('week', o.created_at AT TIME ZONE 'UTC')::date AS week,
    SUM(oi.quantity)::bigint AS quantity
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
JOIN products p ON p.id = oi.product_id
JOIN categories c ON c.id = p.category_id
WHERE o.status IN ('preparing', 'shipped', 'completed')
    AND o.source IN ('olist', 'app')
GROUP BY c.id, c.name, week
ORDER BY c.id, week
"""


DAILY_SQL = """
SELECT
    (o.created_at AT TIME ZONE 'UTC')::date AS day,
    COUNT(*) AS orders
FROM orders o
WHERE o.status IN ('preparing', 'shipped', 'completed')
    AND o.source IN ('olist', 'app')
GROUP BY day
ORDER BY day
"""


# "Stoğa gelince haber ver" talepleri (PBI-54): stok yokken satış sıfır görünür ama talep sıfır değildir
# (sansürlü talep). Talep bırakılan hafta ve adet, satıştan ayrı bir sütunda tutulur.
DEMAND_SQL = """
SELECT
    c.id AS category_id,
    DATE_TRUNC('week', d.created_at AT TIME ZONE 'UTC')::date AS week,
    SUM(d.quantity)::bigint AS requested_quantity
FROM demand_requests d
JOIN products p ON p.id = d.product_id
JOIN categories c ON c.id = p.category_id
GROUP BY c.id, week
ORDER BY c.id, week
"""


def load_sales(database=None):
    return _query(SQL, database)


def load_demand(database=None):
    return _query(DEMAND_SQL, database)


def load_daily_orders(database=None):
    return _query(DAILY_SQL, database)


def _query(sql, database=None):
    target = database or "$POSTGRES_DB"
    result = subprocess.run(
        [
            "docker", "compose", "exec", "-T", "db",
            "sh", "-c",
            f'psql -U "$POSTGRES_USER" -d "{target}" '
            '-v ON_ERROR_STOP=1 --csv -c "$1"',
            "sh", sql,
        ],
        capture_output=True,
        text=True,
        check=True,
        cwd=PROJECT_DIR,
    )

    return pd.read_csv(StringIO(result.stdout))


def build_series(df):
    if df.empty:
        raise ValueError("Satış verisi bulunamadı.")

    df = df.copy()
    df["week"] = pd.to_datetime(df["week"])

    weeks = pd.date_range(
        start=df["week"].min(),
        end=df["week"].max(),
        freq="W-MON",
    )

    series = []

    for category_id, group in df.groupby("category_id"):
        name = group["category_name"].iloc[0]

        weekly = (
            group.set_index("week")["quantity"]
            .reindex(weeks, fill_value=0)
            .rename_axis("week")
            .reset_index()
        )

        weekly["category_id"] = category_id
        weekly["category_name"] = name
        series.append(weekly)

    return pd.concat(series, ignore_index=True)[
        ["category_id", "category_name", "week", "quantity"]
    ]


def add_demand(series, demand):
    """Talep adetlerini requested_quantity sütunu olarak ekler.

    Serinin dışında kalan talepler (satışı olmayan kategori ya da aralık dışı hafta) eklenmez;
    adetleri ikinci değer olarak döner.
    """
    series = series.copy()
    if demand.empty:
        series["requested_quantity"] = 0
        return series, 0

    demand = demand.copy()
    demand["week"] = pd.to_datetime(demand["week"])
    merged = series.merge(demand[["category_id", "week", "requested_quantity"]], on=["category_id", "week"], how="left")
    merged["requested_quantity"] = merged["requested_quantity"].fillna(0).astype("int64")
    dropped = int(demand["requested_quantity"].sum() - merged["requested_quantity"].sum())
    return merged, dropped


def largest_gap_weeks(series):
    """Hiçbir kategoride satış olmayan art arda en uzun hafta sayısı."""
    weekly_total = series.groupby("week")["quantity"].sum().sort_index()
    longest = current = 0
    for total in weekly_total:
        current = current + 1 if total == 0 else 0
        longest = max(longest, current)
    return longest


def data_end(daily, window=DAILY_WINDOW, ratio=INCOMPLETE_RATIO):
    """Verinin bittiği an (dahil olmayan sınır): son geçerli günün ertesi gün 00:00.

    Günlük sipariş sayıları takvime tamamlanır (siparişsiz gün 0). Sondaki gün, önceki `window`
    günün medyanının `ratio` katından az siparişe sahipse veri bitişinin kalıntısı sayılır ve atılır;
    kural son gün eşiği geçene kadar tekrarlanır. Yalnızca serinin sonuna bakılır.
    """
    if daily.empty:
        return None
    counts = daily.assign(day=pd.to_datetime(daily["day"])).set_index("day")["orders"]
    counts = counts.reindex(pd.date_range(counts.index.min(), counts.index.max(), freq="D"), fill_value=0)
    days = list(counts.index)
    while len(days) > window:
        reference = counts.loc[days[-window - 1:-1]].median()
        if counts.loc[days[-1]] >= ratio * reference:
            break
        days.pop()
    return days[-1] + pd.Timedelta(days=1)


def drop_incomplete_weeks(series, end=None, window=INCOMPLETE_WINDOW,
                          ratio=INCOMPLETE_RATIO, max_dropped=MAX_DROPPED_WEEKS):
    """Serinin sonundaki eksik haftaları atar; (seri, atılan haftalar) döner.

    İki kural sırayla uygulanır, ikisi de yalnızca serinin sonuna bakar:
    1. Tarih kuralı: haftanın bitişi (başlangıç + 7 gün) verinin bittiği andan (`end`, bkz. `data_end`)
       sonraysa hafta tam gözlenmemiştir.
    2. Oran kuralı: son haftanın bütün kategorilerdeki toplamı, önceki `window` haftanın
       toplamlarının medyanının `ratio` katından küçükse hafta eksik sayılır. Kural, son
       hafta eşiği geçene kadar tekrarlanır.
    Seri ortasındaki düşüşlere dokunulmaz. `max_dropped` haftadan fazlası atılacaksa hata verilir.
    """
    weekly_total = series.groupby("week")["quantity"].sum().sort_index()
    weeks = list(weekly_total.index)
    dropped = []

    if end is not None:
        while weeks and weeks[-1] + pd.Timedelta(days=7) > end:
            dropped.append(weeks.pop())

    while len(weeks) > window:
        reference = weekly_total.loc[weeks[-window - 1:-1]].median()
        if weekly_total.loc[weeks[-1]] >= ratio * reference:
            break
        dropped.append(weeks.pop())

    if len(dropped) > max_dropped:
        raise ValueError(
            f"Sondan {len(dropped)} hafta eksik görünüyor (sınır {max_dropped}); veri kontrol edilmeli."
        )

    dropped.sort()
    return series[~series["week"].isin(dropped)].reset_index(drop=True), dropped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", help="Veritabanı adı (varsayılan: db servisinin POSTGRES_DB değeri)")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument(
        "--allow-gap", action="store_true",
        help=f"{MAX_GAP_WEEKS} haftadan uzun boş aralığa izin ver",
    )
    parser.add_argument(
        "--keep-incomplete", action="store_true",
        help="Sondaki eksik haftaları atma",
    )
    args = parser.parse_args()

    series = build_series(load_sales(args.database))
    series, dropped_demand = add_demand(series, load_demand(args.database))
    gap = largest_gap_weeks(series)
    if gap > MAX_GAP_WEEKS and not args.allow_gap:
        raise SystemExit(
            f"Seride {gap} hafta boyunca hiç satış yok: Olist ve uygulama siparişlerinin tarihleri örtüşmüyor. "
            "Olist verisini --shift-to-today ile aktarılmış bir veritabanı kullanın ya da --allow-gap verin."
        )

    dropped_weeks = []
    if not args.keep_incomplete:
        end = data_end(load_daily_orders(args.database))
        series, dropped_weeks = drop_incomplete_weeks(series, end)
        print(f"Verinin bittiği gün: {(end - pd.Timedelta(days=1)).date()}")

    series.to_parquet(args.output, index=False)

    sparsity = (series["quantity"] == 0).mean() * 100

    print(f"Kategori / seri sayısı: {series['category_id'].nunique()}")
    print(f"Hafta sayısı: {series['week'].nunique()}")
    print(f"Toplam gözlem: {len(series)}")
    print(f"Toplam satış adedi: {series['quantity'].sum()}")
    print(f"Sıfır satışlı hafta oranı: %{sparsity:.2f}")
    print(f"Başlangıç: {series['week'].min().date()}")
    print(f"Bitiş: {series['week'].max().date()}")
    print(f"En uzun boş aralık: {gap} hafta")
    print(f"Talep adedi (stoğa gelince haber ver): {series['requested_quantity'].sum()}")
    if dropped_demand:
        print(f"Serinin dışında kalan talep adedi: {dropped_demand}")
    if dropped_weeks:
        print("Atılan eksik haftalar: " + ", ".join(str(w.date()) for w in dropped_weeks))
    print(f"Dosya: {args.output}")


if __name__ == "__main__":
    main()
