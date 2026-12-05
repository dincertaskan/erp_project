"""Kullanım: python -m app.reorder_points [--lead-time 7] [--service-level 0.95] [--history-days 182]

Aktif ürünlerin dinamik yeniden sipariş noktasını (PBI-47) satış geçmişinden yeniden hesaplar. Varsayılanlar
REORDER_* ayarlarından gelir. Eşik yalnızca DYNAMIC_REORDER_POINT=true iken kritik stok tanımında kullanılır;
ayar kapalıyken komut çalıştırılsa da ekranlar min_stock'a göre davranmaya devam eder.
Satış verisi değiştikçe (ör. her gece) yeniden çalıştırılmalıdır.
"""

import argparse
import time

from app.core.config import settings
from app.core.database import SessionLocal
from app.services.reorder_point import ReorderPointService


def main() -> int:
    parser = argparse.ArgumentParser(description="Dinamik yeniden sipariş noktalarını hesaplar.")
    parser.add_argument("--lead-time", type=int, help="Tedarik süresi (gün)")
    parser.add_argument("--service-level", type=float, help="Hizmet düzeyi, 0 ile 1 arası (ör. 0.95)")
    parser.add_argument("--history-days", type=int, help="Geriye bakılan gün sayısı")
    args = parser.parse_args()
    if args.service_level is not None and not 0 < args.service_level < 1:
        parser.error("--service-level 0 ile 1 arasında olmalıdır.")
    if args.lead_time is not None and args.lead_time < 1:
        parser.error("--lead-time en az 1 olmalıdır.")

    started = time.perf_counter()
    with SessionLocal() as db:
        summary = ReorderPointService(db).recompute(
            lead_time=args.lead_time, level=args.service_level, history_days=args.history_days
        )
    print(f"Satış geçmişi: {summary.history_start} – {summary.history_end}")
    print(f"Eşiği hesaplanan ürün: {summary.products} (sıfır eşikli: {summary.zero_threshold})")
    print(f"Yeterli geçmişi olmayan, min_stock'ta kalan ürün: {summary.without_history}")
    state = "açık" if settings.DYNAMIC_REORDER_POINT else "kapalı (DYNAMIC_REORDER_POINT=false)"
    print(f"Dinamik eşik: {state}. Süre: {time.perf_counter() - started:.1f} sn")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
