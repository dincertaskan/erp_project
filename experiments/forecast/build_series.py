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


def load_sales(database=None):
    target = database or "$POSTGRES_DB"
    result = subprocess.run(
        [
            "docker", "compose", "exec", "-T", "db",
            "sh", "-c",
            f'psql -U "$POSTGRES_USER" -d "{target}" '
            '-v ON_ERROR_STOP=1 --csv -c "$1"',
            "sh", SQL,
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


def largest_gap_weeks(series):
    """Hiçbir kategoride satış olmayan art arda en uzun hafta sayısı."""
    weekly_total = series.groupby("week")["quantity"].sum().sort_index()
    longest = current = 0
    for total in weekly_total:
        current = current + 1 if total == 0 else 0
        longest = max(longest, current)
    return longest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", help="Veritabanı adı (varsayılan: db servisinin POSTGRES_DB değeri)")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument(
        "--allow-gap", action="store_true",
        help=f"{MAX_GAP_WEEKS} haftadan uzun boş aralığa izin ver",
    )
    args = parser.parse_args()

    series = build_series(load_sales(args.database))
    gap = largest_gap_weeks(series)
    if gap > MAX_GAP_WEEKS and not args.allow_gap:
        raise SystemExit(
            f"Seride {gap} hafta boyunca hiç satış yok: Olist ve uygulama siparişlerinin tarihleri örtüşmüyor. "
            "Olist verisini --shift-to-today ile aktarılmış bir veritabanı kullanın ya da --allow-gap verin."
        )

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
    print(f"Dosya: {args.output}")


if __name__ == "__main__":
    main()
