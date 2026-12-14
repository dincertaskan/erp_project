"""Stok önerisi bakım komutları (PBI-46).

    python -m app.recommendations cleanup            # deneme: silinecek kayıtları sayar, hiçbir şey silmez
    python -m app.recommendations cleanup --apply    # siler (tek işlemde) ve denetim günlüğüne yazar
    python -m app.recommendations cleanup --apply --before 2026-12-01   # yalnızca bu tarihten önce oluşanlar

cleanup, bugünkü üretim kuralına uymayan bekleyen önerileri (ne zaman oluştuklarına bakmadan), mükerrer bekleyen
önerileri ve eski öneri bildirimlerini siler; --before verilirse yalnızca o günden (İstanbul) önce oluşanları.
Neyin silindiği app/services/recommendation_cleanup.py belgesindedir. Tekrar çalıştırılabilir.
"""

import argparse
import sys
from datetime import date

from app.core.database import SessionLocal
from app.services.recommendation_cleanup import cleanup_recommendations


def main() -> int:
    parser = argparse.ArgumentParser(description="Stok önerisi bakım komutları.")
    commands = parser.add_subparsers(dest="command", required=True)
    cleanup = commands.add_parser(
        "cleanup",
        help="Kurala artık uymayan bekleyen önerileri, mükerrerleri ve eski öneri bildirimlerini temizler.",
        description=(
            "Ürünü bugünkü kurala uymayan (pasif ya da stoğu kritik eşiğin altında olmayan) bekleyen öneriler, "
            "ne zaman oluşturulduklarına bakılmadan silinir. Yalnızca eski kayıtları silmek için --before verin."
        ),
    )
    cleanup.add_argument("--apply", action="store_true", help="Kayıtları sil (verilmezse yalnızca sayar)")
    cleanup.add_argument(
        "--before",
        type=date.fromisoformat,
        metavar="YYYY-MM-DD",
        help="Yalnızca bu tarihten (İstanbul saatiyle günün başı) önce oluşturulan kayıtları temizle",
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        counts = cleanup_recommendations(db, apply=args.apply, before=args.before)
    if args.before is not None:
        print(f"Yalnızca {args.before.isoformat()} öncesinde oluşturulan kayıtlar.")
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
