"""Birliktelik kuralları (PBI-55): "bunu alanlar bunları da aldı".

Her sipariş bir sepettir; sepetteki ürünler (ya da kategoriler) kümesi kullanılır, adet önemsizdir.
N tüm sepet sayısı, n(A) A'yı içeren sepet, n(A,B) A ile B'yi birlikte içeren sepet sayısı olmak üzere
A → B kuralı için:

    support    = n(A,B) / N
    confidence = n(A,B) / n(A)          (A'yı alanların B'yi de alma oranı)
    lift       = confidence / (n(B) / N) (1'den büyükse birlikte alınma tesadüften fazladır)

Bir çift en az min_pair_count sepette birlikte geçmeli ve lift min_lift'ten büyük olmalıdır; aksi halde
tek bir siparişteki rastlantı kural sayılırdı. Her çiftten iki yönlü kural çıkar (confidence yönle değişir).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from itertools import combinations

# Olist verisinde ölçülen seyreklik için seçilen varsayılanlar (experiments/results/README.md, Birliktelik analizi).
MIN_PAIR_COUNT = 2
MIN_CATEGORY_PAIR_COUNT = 3
MIN_LIFT = 1.0


@dataclass(frozen=True)
class BasketCounts:
    baskets: int
    items: Mapping[int, int]
    # Sırasız çift (küçük id önce) → birlikte geçtiği sepet sayısı
    pairs: Mapping[tuple[int, int], int]


@dataclass(frozen=True)
class Rule:
    antecedent: int
    consequent: int
    pair_count: int
    support: float
    confidence: float
    lift: float


def count_baskets(baskets: Iterable[Iterable[int]]) -> BasketCounts:
    """Sepet listesinden sayımlar; veritabanındaki toplu sorgunun küçük veri için karşılığı."""
    total = 0
    items: Counter[int] = Counter()
    pairs: Counter[tuple[int, int]] = Counter()
    for basket in baskets:
        unique = sorted(set(basket))
        if not unique:
            continue
        total += 1
        items.update(unique)
        pairs.update(combinations(unique, 2))
    return BasketCounts(baskets=total, items=dict(items), pairs=dict(pairs))


def mine_rules(counts: BasketCounts, *, min_pair_count: int, min_lift: float = MIN_LIFT) -> list[Rule]:
    """Eşikleri geçen iki yönlü kurallar; öncül başına confidence, lift ve birlikte sayısına göre sıralı."""
    if min_pair_count < 1:
        raise ValueError("min_pair_count en az 1 olmalıdır.")
    rules: list[Rule] = []
    n = counts.baskets
    for (a, b), together in counts.pairs.items():
        if together < min_pair_count:
            continue
        # lift = n(A,B)·N / (n(A)·n(B)); simetrik olduğu için iki yön için bir kez hesaplanır.
        lift = together * n / (counts.items[a] * counts.items[b])
        if lift <= min_lift:
            continue
        for x, y in ((a, b), (b, a)):
            rules.append(Rule(x, y, together, together / n, together / counts.items[x], lift))
    rules.sort(key=lambda r: (r.antecedent, -r.confidence, -r.lift, -r.pair_count, r.consequent))
    return rules


def coverage(rules: Iterable[Rule]) -> set[int]:
    """En az bir kuralı olan (öncülü olduğu) öğeler."""
    return {rule.antecedent for rule in rules}
