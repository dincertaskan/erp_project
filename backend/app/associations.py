"""Kullanım: python -m app.associations [--min-pair-count 2] [--min-category-pair-count 3] [--min-lift 1.0]

"Bunu alanlar bunları da aldı" önerisinin (PBI-55) birliktelik kurallarını iptal edilmemiş siparişlerden
(uygulama ve Olist) yeniden çıkarır. Eski kurallar silinir ve yenileri tek işlemde yazılır; komut tekrar
çalıştırılabilir. Sipariş verisi değiştikçe (ör. Olist aktarımından sonra ve her gece) çalıştırılmalıdır.
"""

import argparse
import time

from app.core.database import SessionLocal
from app.domain.associations import MIN_CATEGORY_PAIR_COUNT, MIN_LIFT, MIN_PAIR_COUNT
from app.services.association_service import AssociationService


def _percent(part: int, whole: int) -> str:
    return f"%{100 * part / whole:.2f}" if whole else "-"


def main() -> int:
    parser = argparse.ArgumentParser(description="Birlikte alınan ürün kurallarını hesaplar.")
    parser.add_argument(
        "--min-pair-count", type=int, default=MIN_PAIR_COUNT, help="Ürün çiftinin en az birlikte geçtiği sipariş"
    )
    parser.add_argument(
        "--min-category-pair-count",
        type=int,
        default=MIN_CATEGORY_PAIR_COUNT,
        help="Kategori çiftinin en az birlikte geçtiği sipariş",
    )
    parser.add_argument("--min-lift", type=float, default=MIN_LIFT, help="Kuralın aşması gereken lift")
    args = parser.parse_args()
    if args.min_pair_count < 1 or args.min_category_pair_count < 1:
        parser.error("Birlikte sipariş eşikleri en az 1 olmalıdır.")
    if args.min_lift < 0:
        parser.error("--min-lift negatif olamaz.")

    started = time.perf_counter()
    with SessionLocal() as db:
        s = AssociationService(db).recompute(
            min_pair_count=args.min_pair_count,
            min_category_pair_count=args.min_category_pair_count,
            min_lift=args.min_lift,
        )
    print(
        f"Sipariş (sepet): {s.baskets}, birden çok ürünlü: {s.multi_product_baskets} "
        f"({_percent(s.multi_product_baskets, s.baskets)})"
    )
    print(
        f"Ürün kuralı: {s.product_rules}, kuralı olan ürün: {s.covered_products} / {s.products} "
        f"({_percent(s.covered_products, s.products)})"
    )
    print(f"Kategori kuralı: {s.category_rules}, kuralı olan kategori: {s.covered_categories}")
    print(f"Süre: {time.perf_counter() - started:.1f} sn")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
