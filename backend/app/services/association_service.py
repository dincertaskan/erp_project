"""Birlikte alınan ürün kurallarının yeniden hesaplanması (PBI-55).

Olist siparişlerinin çoğu tek ürünlüdür; ürün düzeyi kurallar yalnızca küçük bir ürün kümesini kapsar.
Bu yüzden kategori düzeyi kurallar da çıkarılır ve öneri sırasında ürün kuralı yetmeyen ürünlerde
kullanılır (bkz. CatalogService.also_bought).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.core import clock
from app.domain.associations import MIN_CATEGORY_PAIR_COUNT, MIN_LIFT, MIN_PAIR_COUNT, coverage, mine_rules
from app.repositories.association_repository import AssociationRepository, Level


@dataclass
class AssociationSummary:
    baskets: int
    multi_product_baskets: int
    products: int
    product_rules: int
    covered_products: int
    category_rules: int
    covered_categories: int


class AssociationService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AssociationRepository(db)

    def recompute(
        self,
        *,
        min_pair_count: int = MIN_PAIR_COUNT,
        min_category_pair_count: int = MIN_CATEGORY_PAIR_COUNT,
        min_lift: float = MIN_LIFT,
        now: datetime | None = None,
    ) -> AssociationSummary:
        """Tüm kuralları baştan hesaplar; eski kurallar silinip yenileri aynı işlemde yazılır ve commit edilir."""
        products = self.repo.basket_counts(Level.PRODUCT, min_pair_count=min_pair_count)
        categories = self.repo.basket_counts(Level.CATEGORY, min_pair_count=min_category_pair_count)
        product_rules = mine_rules(products, min_pair_count=min_pair_count, min_lift=min_lift)
        category_rules = mine_rules(categories, min_pair_count=min_category_pair_count, min_lift=min_lift)
        self.repo.replace_all(product_rules, category_rules, now or clock.now())
        summary = AssociationSummary(
            baskets=products.baskets,
            multi_product_baskets=self.repo.multi_product_baskets(),
            products=self.repo.product_count(),
            product_rules=len(product_rules),
            covered_products=len(coverage(product_rules)),
            category_rules=len(category_rules),
            covered_categories=len(coverage(category_rules)),
        )
        self.db.commit()
        return summary
