"""Haftalık talep tahminlerini üretip forecasts tablosuna yazar (PBI-45).

    python -m app.forecasts                       # bu hafta ve sonraki 3 hafta
    python -m app.forecasts --weeks-ahead 8
    python -m app.forecasts --as-of 2018-08-20    # geçmiş bir haftaya göre (tarihleri kaydırılmamış Olist verisi)

Uygulama içinde zamanlayıcı yoktur: arka uç birden fazla worker ile çalışabildiği için zamanlayıcı her worker'da
ayrı ayrı tetiklenirdi. Komut haftada bir (Pazartesi gece) sunucunun zamanlayıcısından (cron, systemd timer)
çalıştırılır, ör. docker compose -f docker-compose.prod.yml exec -T backend python -m app.forecasts.
Tekrar çalıştırılabilir: aynı hafta için var olan tahminlerin üzerine yazılır, kayıt çoğalmaz.
"""

import argparse
import sys
from datetime import date

from app.core.database import SessionLocal
from app.services.forecast_service import MAX_WEEKS_AHEAD, ForecastService


def main() -> int:
    parser = argparse.ArgumentParser(description="Kategori bazlı haftalık talep tahminlerini üretir.")
    parser.add_argument(
        "--weeks-ahead", type=int, default=4, help=f"Kaç haftalık tahmin üretileceği (1–{MAX_WEEKS_AHEAD})"
    )
    parser.add_argument("--as-of", type=date.fromisoformat, help="Bu tarihin haftasından başla (YYYY-AA-GG)")
    args = parser.parse_args()
    if not 1 <= args.weeks_ahead <= MAX_WEEKS_AHEAD:
        parser.error(f"--weeks-ahead 1 ile {MAX_WEEKS_AHEAD} arasında olmalıdır")

    with SessionLocal() as db:
        result = ForecastService(db).generate(weeks_ahead=args.weeks_ahead, today=args.as_of)
    print(
        f"Tamamlandı: {result.week} haftasından başlayarak {result.weeks_ahead} hafta, "
        f"{result.categories} kategori, {result.rows} tahmin ({result.model_name})."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
