"""Birliktelik analizi: birliktelik kurallarının seyrekliği ve öneri kaynakları (PBI-55).

Backend ortamında, kuralları python -m app.associations ile doldurulmuş bir veritabanında çalışır; yalnızca okur.

    cd backend
    DATABASE_URL=postgresql+psycopg://erp:erp@127.0.0.1:5434/erp_assoc \\
        python ../experiments/birliktelik_analizi.py --sample 1000 > ../experiments/results/birliktelik-ozet.txt

Ölçülenler: sipariş (sepet) sayısı ve birden çok ürünlü sepet oranı; ürün ve kategori düzeyinde her
"en az birlikte sipariş" eşiğinde (lift > 1) kural sayısı ve kapsama (en az bir kuralı olan ürün oranı);
rastgele seçilen görünür ve stokta ürünlerde "Bunu alanlar bunları da aldı" listesinin kaynakları
(birlikte_alinan / kategori) ve servis süresi.
"""

import argparse
import random
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import func, select  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.domain.associations import MIN_LIFT, coverage, mine_rules  # noqa: E402
from app.models import Category, CategoryAssociation, Product, ProductAssociation  # noqa: E402
from app.repositories.association_repository import AssociationRepository, Level  # noqa: E402
from app.services.shop_service import CatalogService  # noqa: E402

THRESHOLDS = (1, 2, 3, 4, 5, 10)


def pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:.2f}" if whole else "-"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=1000, help="Öneri kaynağı için örneklenen ürün")
    parser.add_argument("--seed", type=int, default=20261205)
    args = parser.parse_args()

    with SessionLocal() as db:
        repo = AssociationRepository(db)
        products = repo.basket_counts(Level.PRODUCT, min_pair_count=1)
        categories = repo.basket_counts(Level.CATEGORY, min_pair_count=1)
        multi = repo.multi_product_baskets()
        total_products = repo.product_count()
        total_categories = db.scalar(select(func.count()).select_from(Category))
        visible_ids = db.scalars(
            select(Product.id)
            .join(Category, Category.id == Product.category_id)
            .where(Product.is_active.is_(True), Category.is_active.is_(True), Product.stock > 0)
            .order_by(Product.id)
        ).all()
        stored = db.scalar(select(func.count()).select_from(ProductAssociation))

        print(f"Sepet (iptal edilmemiş sipariş): {products.baskets}")
        print(f"Birden çok ürünlü sepet: {multi} (%{pct(multi, products.baskets)})")
        print(f"Ürün: {total_products}, satılmış ürün: {len(products.items)}, görünür ve stokta: {len(visible_ids)}")
        print(f"Kategori: {total_categories}, satılmış kategori: {len(categories.items)}")
        print(f"Saklanan ürün kuralı (komutun varsayılan eşikleriyle): {stored}")
        print()
        print(f"Ürün düzeyi (lift > {MIN_LIFT})")
        print(
            "| En az birlikte sipariş | Çift | Kural (iki yön) | Kuralı olan ürün "
            "| Kapsama (tüm ürün) | Kapsama (satılmış) |"
        )
        print("|---|---|---|---|---|---|")
        for t in THRESHOLDS:
            rules = mine_rules(products, min_pair_count=t)
            pairs = sum(1 for n in products.pairs.values() if n >= t)
            covered = len(coverage(rules))
            print(
                f"| {t} | {pairs} | {len(rules)} | {covered} | %{pct(covered, total_products)} "
                f"| %{pct(covered, len(products.items))} |"
            )
        print()
        print(f"Kategori düzeyi (farklı kategoriler, lift > {MIN_LIFT})")
        print("| En az birlikte sipariş | Çift | Kural (lift > 1) | Kuralı olan kategori |")
        print("|---|---|---|---|")
        for t in THRESHOLDS:
            rules = mine_rules(categories, min_pair_count=t)
            pairs = sum(1 for n in categories.pairs.values() if n >= t)
            print(f"| {t} | {pairs} | {len(rules)} | {len(coverage(rules))} |")

        print()
        sample = random.Random(args.seed).sample(list(visible_ids), min(args.sample, len(visible_ids)))
        service = CatalogService(db)
        reasons: Counter[str] = Counter()
        first: Counter[str] = Counter()
        sizes: Counter[int] = Counter()
        durations: list[float] = []
        for product_id in sample:
            started = time.perf_counter()
            items = service.also_bought(product_id)
            durations.append((time.perf_counter() - started) * 1000)
            sizes[len(items)] += 1
            reasons.update(item.reason.value for item in items)
            first[items[0].reason.value if items else "boş"] += 1
        db.rollback()
        shown = sum(reasons.values())
        print(f"Öneri kaynakları ({len(sample)} rastgele görünür ve stokta ürün, tohum {args.seed}, 4 öneri)")
        for reason, n in reasons.most_common():
            print(f"- {reason}: {n} öneri (%{pct(n, shown)})")
        with_rule = len(sample) - first["kategori"] - first["boş"]
        print(f"- En az bir birlikte_alinan önerisi olan ürün: {with_rule} (%{pct(with_rule, len(sample))})")
        ruled_categories = set(db.scalars(select(CategoryAssociation.category_id)).all())
        in_ruled = db.scalar(
            select(func.count()).where(Product.id.in_(sample), Product.category_id.in_(ruled_categories))
        )
        print(f"- Kategorisinin birliktelik kuralı olan ürün: {in_ruled} (%{pct(in_ruled, len(sample))})")
        print(f"- Liste uzunluğu dağılımı: {dict(sorted(sizes.items()))}")
        durations.sort()
        p95 = durations[max(round(0.95 * len(durations)) - 1, 0)]
        print(f"- Servis süresi: medyan {statistics.median(durations):.1f} ms, p95 {p95:.1f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
