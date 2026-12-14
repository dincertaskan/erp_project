"""Stok önerisi bakım komutları (PBI-46).

    python -m app.recommendations cleanup            # deneme: silinecek kayıtları sayar, hiçbir şey silmez
    python -m app.recommendations cleanup --apply    # siler (tek işlemde) ve denetim günlüğüne yazar

cleanup, düzeltilmiş "Öneri Üret" hatasının bıraktığı bekleyen önerileri ve eski öneri bildirimlerini siler;
neyin silindiği app/services/recommendation_cleanup.py belgesindedir. Tekrar çalıştırılabilir.
"""

import argparse
import sys

from app.core.database import SessionLocal
from app.services.recommendation_cleanup import cleanup_recommendations


def main() -> int:
    parser = argparse.ArgumentParser(description="Stok önerisi bakım komutları.")
    commands = parser.add_subparsers(dest="command", required=True)
    cleanup = commands.add_parser("cleanup", help="Eski öneri üretiminin bıraktığı kayıtları temizler.")
    cleanup.add_argument("--apply", action="store_true", help="Kayıtları sil (verilmezse yalnızca sayar)")
    args = parser.parse_args()

    with SessionLocal() as db:
        counts = cleanup_recommendations(db, apply=args.apply)
    print(f"Kurala uymayan bekleyen öneri: {counts.ineligible}")
    print(f"Mükerrer bekleyen öneri: {counts.duplicates}")
    print(f"Eski öneri bildirimi: {counts.notifications}")
    if args.apply:
        print(f"Silindi: toplam {counts.total} kayıt.")
    else:
        print("Deneme çalıştırması, hiçbir kayıt silinmedi. Silmek için --apply ekleyin.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
