"""Kullanım: python -m app.olist --data-dir data/olist [--sample 1000] [--reset] [--scale 10] [--shift-to-today]

--shift-to-today: tüm sipariş zamanları tek bir sabit süreyle ileri kaydırılır; en son Olist siparişi
aktarım anına (İstanbul saatiyle bugün) düşer, sıra ve aralar korunur. Ayrıntılar: app/olist/importer.py.
Başlangıç stoğu son 8 haftanın satışına göre stok defterinden yazılır; bunun için aktif bir yönetici
hesabı gerekir (python -m app.seed).
"""

import argparse
import sys
import time
from pathlib import Path

from app.core.database import SessionLocal
from app.olist.importer import OlistError, OlistImporter, Summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Olist açık veri setini veritabanına aktarır.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/olist"), help="CSV dosyalarının klasörü")
    parser.add_argument("--sample", type=int, help="Yalnızca en eski N siparişi yükle (demo ve CI için)")
    parser.add_argument("--reset", action="store_true", help="Önceki Olist kayıtlarını silip yeniden yükle")
    parser.add_argument("--scale", type=int, default=1, help="Siparişleri N kat çoğalt (Deney 2)")
    parser.add_argument(
        "--shift-to-today",
        action="store_true",
        help="Tüm sipariş tarihlerini, en son sipariş bugüne düşecek şekilde sabit bir süreyle ileri kaydır",
    )
    args = parser.parse_args()

    started = time.perf_counter()
    with SessionLocal() as db:
        importer = OlistImporter(db, args.data_dir)
        summary = Summary()
        try:
            importer.check_files()
            if importer.already_loaded():
                if not args.reset:
                    print("Olist verisi zaten yüklü. Yeniden yüklemek için --reset kullanın.", file=sys.stderr)
                    return 1
                importer.reset(summary)
                print(f"Silinenler: {summary.deleted}")
            summary = importer.load(sample=args.sample, scale=max(1, args.scale), shift_to_today=args.shift_to_today)
        except OlistError as exc:
            print(f"Hata: {exc}", file=sys.stderr)
            return 1

    elapsed = time.perf_counter() - started
    print(
        f"Tamamlandı ({elapsed:.1f} sn): {summary.categories} yeni kategori, {summary.products} ürün, "
        f"{summary.customers} müşteri, {summary.orders} sipariş, {summary.order_items} sipariş kalemi, "
        f"{summary.initial_stock_movements} ürüne başlangıç stoğu."
    )
    if args.shift_to_today:
        print(f"Tarihler {summary.shift.days} gün ileri kaydırıldı.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
