"""Deney 2 (ek): aynı uç noktaların indeksli ve indekssiz koşulda uçtan uca HTTP yanıt süreleri.

app.benchmarks.indexes'in ölçtüğü uç noktalar (ENDPOINTS) aynı parametrelerle HTTP üzerinden çağrılır:
istekler sırayla (eşzamanlı değil) gönderilir; her uç noktada önce --warmup ısınma isteği, ardından
--repetitions ölçülen istek. Süre istemcide ölçülür (ağ, kimlik doğrulama, uygulama ve JSON serileştirme
dahil). İndeksler ölçüm aracının --only drop|create komutuyla kaldırılır ve her durumda geri eklenir.

Betik backend'i --database veritabanına bağlayarak yeniden başlatır (db konteynerine dokunmaz) ve bitince
varsayılana döndürür. Ölçüm aracı, imajdaki değil --backend-dir klasöründeki kodla tek seferlik konteynerde
çalışır. Sonuçlar --out CSV'sine yazılır; özet (p50 / p95, hızlanma) standart çıktıya.

Örnek:
    ERP_PASSWORD=... python deney2_http.py --database erp_deney2 --repetitions 30
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx
import numpy as np

ROOT = Path(__file__).resolve().parent
CONDITIONS = ("indeksli", "indekssiz")


class Stack:
    def __init__(self, compose_dir: Path, backend_dir: Path, database: str, base_url: str):
        self.compose_dir, self.backend_dir, self.database, self.base_url = compose_dir, backend_dir, database, base_url

    def compose(self, *args: str, **kwargs) -> subprocess.CompletedProcess:
        return subprocess.run(["docker", "compose", *args], cwd=self.compose_dir, check=True, **kwargs)

    def tool(self, only: str) -> str:
        user = os.environ.get("POSTGRES_USER", "erp")
        password = os.environ.get("POSTGRES_PASSWORD", "erp")
        url = f"postgresql+psycopg://{user}:{password}@db:5432/{self.database}"
        command = ("run", "--rm", "--no-deps", "-T", "-v", f"{self.backend_dir}:/app", "-w", "/app")
        command += ("-e", f"DATABASE_URL={url}", "backend", "python", "-m", "app.benchmarks.indexes", "--only", only)
        return self.compose(*command, capture_output=True, text=True, encoding="utf-8").stdout

    def restart_backend(self, database: str | None) -> None:
        env = {**os.environ}
        if database:
            env["POSTGRES_DB"] = database
        else:
            env.pop("POSTGRES_DB", None)
        self.compose("up", "-d", "--no-deps", "backend", env=env)
        for _ in range(60):
            try:
                if httpx.get(f"{self.base_url}/health", timeout=2).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(1)
        raise SystemExit("Backend 60 saniyede hazır olmadı.")


def measure(client: httpx.Client, requests: dict[str, str], condition: str, args, writer) -> None:
    for name, request in requests.items():
        method, path = request.split(" ", 1)
        for repetition in range(-args.warmup + 1, args.repetitions + 1):
            began = time.perf_counter()
            response = client.request(method, path)
            elapsed = (time.perf_counter() - began) * 1000
            if repetition >= 1:  # 0 ve altı ısınma, yazılmaz
                writer.writerow([condition, name, repetition, response.status_code, round(elapsed, 2)])
        print(f"{condition:<10} {name}", flush=True)


def summary(path: Path) -> None:
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    errors = [r for r in rows if r["status"] != "200"]
    if errors:
        print(
            f"Uyarı: {len(errors)} istek 200 dışında yanıt aldı (ilk: {errors[0]['endpoint']} {errors[0]['status']})."
        )
    print(f"\n{'uç nokta':<26}{'indeksli p50':>14}{'p95':>9}{'indekssiz p50':>15}{'p95':>9}{'p50 oranı':>11}")
    for name in dict.fromkeys(r["endpoint"] for r in rows):
        values = {
            c: np.array([float(r["ms"]) for r in rows if r["endpoint"] == name and r["condition"] == c])
            for c in CONDITIONS
        }
        if any(len(v) == 0 for v in values.values()):
            continue
        p = {c: np.percentile(v, [50, 95]) for c, v in values.items()}
        ratio = p["indekssiz"][0] / p["indeksli"][0]
        print(
            f"{name:<26}{p['indeksli'][0]:>14.1f}{p['indeksli'][1]:>9.1f}"
            f"{p['indekssiz'][0]:>15.1f}{p['indekssiz'][1]:>9.1f}{ratio:>10.2f}×"
        )
    print("Süreler ms; p95 doğrusal enterpolasyonlu yüzdelik. Oran = indekssiz p50 / indeksli p50.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default=os.environ.get("ERP_API", "http://localhost:8000"))
    parser.add_argument("--email", default=os.environ.get("ERP_EMAIL", "yonetici@example.com"))
    parser.add_argument("--password", default=os.environ.get("ERP_PASSWORD"), help="ya da ERP_PASSWORD")
    parser.add_argument("--database", required=True, help="ölçülen veritabanı (ör. erp_deney2; seed + Olist)")
    parser.add_argument("--repetitions", type=int, default=30)
    parser.add_argument("--warmup", type=int, default=3, help="uç nokta başına ısınma isteği")
    parser.add_argument(
        "--compose-dir", type=Path, default=Path(os.environ.get("ERP_COMPOSE_DIR", ROOT.parent)), help="ana proje"
    )
    parser.add_argument("--backend-dir", type=Path, default=ROOT.parent / "backend", help="ölçüm aracının kodu")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "deney2-http.csv")
    parser.add_argument("--summary", type=Path, help="ölçmeden yalnızca var olan CSV'nin özeti")
    args = parser.parse_args()
    if args.summary:
        summary(args.summary)
        return 0
    if not args.password:
        raise SystemExit("Yönetici şifresini --password ya da ERP_PASSWORD ile verin.")

    stack = Stack(args.compose_dir.resolve(), args.backend_dir.resolve(), args.database, args.base_url)
    requests = json.loads(stack.tool("urls"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    try:
        stack.restart_backend(args.database)
        login = httpx.post(f"{args.base_url}/auth/login", json={"email": args.email, "password": args.password})
        login.raise_for_status()
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        with (
            args.out.open("w", newline="", encoding="utf-8") as handle,
            httpx.Client(base_url=args.base_url, headers=headers, timeout=60) as client,
        ):
            writer = csv.writer(handle)
            writer.writerow(["condition", "endpoint", "repetition", "status", "ms"])
            for condition in CONDITIONS:
                stack.tool("create" if condition == "indeksli" else "drop")
                measure(client, requests, condition, args, writer)
                handle.flush()
    finally:
        stack.tool("create")
        stack.restart_backend(None)
    summary(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
