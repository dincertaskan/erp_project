"""Kullanım: python -m app.notifications [--date YYYY-MM-DD]

Beklenen teslim tarihi geçmiş, teslim beklenen satın alma siparişleri için personele "geciken satın alma"
bildirimi üretir (PBI-51). Uygulama içinde zamanlayıcı yoktur; komut cron ile (ör. her sabah) çalıştırılır.
Her kullanıcıya sipariş başına bir kez bildirilir, komut tekrar çalıştırılabilir. Tarih verilmezse bugün
(İstanbul) kullanılır.
"""

import argparse
from datetime import date

from app.core.database import SessionLocal
from app.services.notifications import notify_late_purchase_orders


def main() -> int:
    parser = argparse.ArgumentParser(description="Geciken satın alma siparişlerini bildirir.")
    parser.add_argument("--date", type=date.fromisoformat, help="Gün (YYYY-MM-DD); varsayılan bugün")
    args = parser.parse_args()
    with SessionLocal() as db:
        late, created = notify_late_purchase_orders(db, args.date)
    print(f"Geciken satın alma siparişi: {late}, yeni bildirim: {created}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
