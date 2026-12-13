"""Dinamik yeniden sipariş noktası (PBI-47).

Kritik stok eşiği, tedarik süresi boyunca beklenen talebin üst kantilidir: stok bu eşiğin altına
düştüğünde sipariş verilirse yeni mal gelene kadar talep, hizmet düzeyi olasılığıyla karşılanır.

Talep dağılımı ürünün satış geçmişinden ampirik olarak çıkarılır: geçmişteki her ardışık "tedarik süresi
kadar gün"lük pencerenin toplam satışı bir gözlemdir ve eşik bu gözlemlerin hizmet düzeyindeki kantilidir.
Satış, ciro kuralıyla aynı siparişlerden (onaylanmış ve iptal edilmemiş) ve sipariş tarihine göre sayılır;
Olist siparişleri stok hareketi yazmadığı için stok defteri değil sipariş satırları kullanılır.

Tahmin servisi (PBI-45) gelince aynı eşik, tahminin conformal üst sınırından da beslenebilir;
yalnızca lead_time_demand_quantile yerine tahmin tablosu okunur, eşiğin kullanıldığı yerler değişmez.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy import bindparam, func, select, update
from sqlalchemy.orm import Session

from app.core import clock
from app.core.config import settings
from app.domain.revenue import is_revenue
from app.models import Order, OrderItem, Product


def lead_time_demand_quantile(daily: Sequence[int], lead_time: int, level: float) -> int:
    """Günlük satış dizisinde ardışık lead_time günlük toplamların level kantili (ters ampirik dağılım).

    Kantil gözlenmiş bir değerdir ve yukarı yuvarlanır: 20 pencerede %95, en büyük 19. değer değil 19. sıradaki
    değerdir (ceil(0,95 x 20) = 19). Böylece eşik hiçbir zaman geçmişte görülmemiş bir sayı olmaz.
    """
    if not 0 < level < 1:
        raise ValueError("Kantil düzeyi 0 ile 1 arasında olmalıdır.")
    if lead_time < 1:
        raise ValueError("Tedarik süresi en az 1 gün olmalıdır.")
    if len(daily) < lead_time:
        raise ValueError("Satış geçmişi tedarik süresinden kısa.")
    window = sum(daily[:lead_time])
    sums = [window]
    for i in range(lead_time, len(daily)):
        window += daily[i] - daily[i - lead_time]
        sums.append(window)
    sums.sort()
    return sums[max(math.ceil(level * len(sums)) - 1, 0)]


@dataclass
class ReorderSummary:
    products: int = 0  # Eşiği hesaplanan aktif ürün
    without_history: int = 0  # Yeterli satış geçmişi olmadığı için min_stock'ta kalan ürün
    zero_threshold: int = 0  # Dönemde hiç satılmadığı için eşiği 0 olan ürün (yalnızca tükenince uyarır)
    history_start: date | None = None
    history_end: date | None = None


class ReorderPointService:
    def __init__(self, db: Session):
        self.db = db

    def recompute(
        self,
        *,
        now: datetime | None = None,
        lead_time: int | None = None,
        level: float | None = None,
        history_days: int | None = None,
    ) -> ReorderSummary:
        """Tüm aktif ürünlerin reorder_point değerini yeniden yazar ve commit eder.

        Geçmiş, bugünden önceki history_days tam gündür (bugün yarım gün olduğu için sayılmaz). Ürünün ilk
        satışı bu aralığın içindeyse geçmiş ilk satıştan başlar; böylece yeni ürünün satılmadığı (henüz
        katalogda olmadığı) günler sıfır talep sayılmaz. Bu kısaltılmış geçmiş tedarik süresinin iki katından
        azsa ya da ürün hiç satılmamışsa eşik boş bırakılır ve min_stock kullanılmaya devam eder.
        """
        lead_time = lead_time or settings.REORDER_LEAD_TIME_DAYS
        level = level or settings.REORDER_SERVICE_LEVEL
        history_days = history_days or settings.REORDER_HISTORY_DAYS
        end = clock.start_of_day(now or clock.now()).date()  # hariç
        start = end - timedelta(days=history_days)
        summary = ReorderSummary(history_start=start, history_end=end - timedelta(days=1))

        sale_day = func.date(func.timezone(str(clock.BUSINESS_TZ), Order.created_at))
        start_at = datetime.combine(start, datetime.min.time(), clock.BUSINESS_TZ)
        end_at = datetime.combine(end, datetime.min.time(), clock.BUSINESS_TZ)

        first_sale: dict[int, date] = dict(
            self.db.execute(
                select(OrderItem.product_id, func.min(sale_day))
                .join(Order, Order.id == OrderItem.order_id)
                .where(is_revenue(), Order.created_at < end_at)
                .group_by(OrderItem.product_id)
            ).all()
        )
        daily: dict[int, dict[date, int]] = defaultdict(dict)
        for product_id, day, quantity in self.db.execute(
            select(OrderItem.product_id, sale_day, func.sum(OrderItem.quantity))
            .join(Order, Order.id == OrderItem.order_id)
            .where(is_revenue(), Order.created_at >= start_at, Order.created_at < end_at)
            .group_by(OrderItem.product_id, sale_day)
        ).all():
            daily[product_id][day] = int(quantity)

        product_ids = self.db.scalars(select(Product.id).where(Product.is_active.is_(True))).all()
        values: list[dict] = []
        for product_id in product_ids:
            first = first_sale.get(product_id)
            begin = max(start, first) if first is not None else None
            if begin is None or (end - begin).days < 2 * lead_time:
                summary.without_history += 1
                values.append({"pid": product_id, "rp": None})
                continue
            sales = daily.get(product_id, {})
            series = [sales.get(begin + timedelta(days=i), 0) for i in range((end - begin).days)]
            threshold = lead_time_demand_quantile(series, lead_time, level)
            summary.products += 1
            summary.zero_threshold += threshold == 0
            values.append({"pid": product_id, "rp": threshold})

        # Çekirdek UPDATE: ürünün sürüm numarası (iyimser kilit) değişmez, eşik stoğu etkilemez.
        table = Product.__table__
        statement = update(table).where(table.c.id == bindparam("pid")).values(reorder_point=bindparam("rp"))
        for i in range(0, len(values), 1000):
            self.db.execute(statement, values[i : i + 1000])
        self.db.commit()
        return summary
