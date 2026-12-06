"""Genel yük testi: locustfile.py senaryosunu sırayla farklı sanal kullanıcı sayılarıyla çalıştırır.

Her koşu Locust'un CSV çıktısını results/<önek>-<kullanıcı>_stats.csv (ve _stats_history, _failures,
_exceptions) dosyalarına yazar; bitince analyze_yuk.py özeti verir. Koşular arasında --pause kadar beklenir.

Örnek (5'er dakika, 50 ve 100 kullanıcı):
    ERP_PASSWORD=... python yuk_testi.py --host http://localhost:8000 --users 50,100 --duration 5m
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default=os.environ.get("ERP_API", "http://localhost:8000"))
    parser.add_argument("--users", default="50,100", help="virgülle sanal kullanıcı sayıları")
    parser.add_argument("--spawn-rate", type=float, default=10, help="saniyede başlatılan kullanıcı")
    parser.add_argument("--duration", default="5m", help="koşu süresi (Locust biçimi: 30s, 5m)")
    parser.add_argument("--prefix", default="yuk", help="results/ altındaki dosya öneki")
    parser.add_argument("--pause", type=int, default=30, help="koşular arası bekleme (sn)")
    args = parser.parse_args()
    if not os.environ.get("ERP_PASSWORD"):
        raise SystemExit("Demo hesap şifresini ERP_PASSWORD ile verin.")

    prefixes = []
    levels = [int(u) for u in args.users.split(",")]
    for index, users in enumerate(levels):
        prefix = ROOT / "results" / f"{args.prefix}-{users}"
        prefixes.append(str(prefix))
        command = [
            sys.executable,
            "-m",
            "locust",
            "-f",
            str(ROOT / "locustfile.py"),
            "--host",
            args.host,
            "--headless",
            "--only-summary",
            "-u",
            str(users),
            "-r",
            str(args.spawn_rate),
            "-t",
            args.duration,
            "--csv",
            str(prefix),
            "--csv-full-history",
        ]
        print(f"Locust: {users} kullanıcı, {args.duration} → {prefix}_stats.csv", flush=True)
        # Locust, isteklerin bir kısmı başarısız olunca 1 ile çıkar; özet yine yazılır.
        # PYTHONUTF8: Windows'ta Locust CSV'yi sistem kod sayfasıyla yazmasın (uç nokta adları Türkçe).
        result = subprocess.run(command, cwd=ROOT, env={**os.environ, "PYTHONUTF8": "1"})
        if result.returncode not in (0, 1):
            return result.returncode
        if index < len(levels) - 1:
            time.sleep(args.pause)

    return subprocess.run([sys.executable, str(ROOT / "analyze_yuk.py"), *prefixes], cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
