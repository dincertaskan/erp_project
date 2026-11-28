"""Kategori bazında haftalık satış serisinin hazırlanması."""

from pathlib import Path
from io import StringIO
import subprocess

import pandas as pd


OUTPUT = Path(__file__).resolve().parent / "series.parquet"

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


def load_sales():
    result = subprocess.run(
        [
            "docker", "compose", "exec", "-T", "db",
            "sh", "-c",
            'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" '
            '-v ON_ERROR_STOP=1 --csv -c "$1"',
            "sh", SQL,
        ],
        capture_output=True,
        text=True,
        check=True,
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


def main():
    sales = load_sales()
    series = build_series(sales)

    series.to_parquet(OUTPUT, index=False)

    sparsity = (series["quantity"] == 0).mean() * 100

    print(f"Kategori / seri sayısı: {series['category_id'].nunique()}")
    print(f"Hafta sayısı: {series['week'].nunique()}")
    print(f"Toplam gözlem: {len(series)}")
    print(f"Toplam satış adedi: {series['quantity'].sum()}")
    print(f"Sıfır satışlı hafta oranı: %{sparsity:.2f}")
    print(f"Başlangıç: {series['week'].min().date()}")
    print(f"Bitiş: {series['week'].max().date()}")
    print(f"Dosya: {OUTPUT}")


if __name__ == "__main__":
    main()