"""Locust yük testi özeti ve gereksinim hedefiyle karşılaştırma.

Kullanım: python analyze_yuk.py results/yuk-50 results/yuk-100 [> results/yuk-ozet.txt]
(öneklere _stats.csv eklenir; doğrudan *_stats.csv yolu da verilebilir)

Her uç nokta ve toplam (Aggregated) için: istek sayısı, başarısız istek oranı, saniyedeki istek (RPS),
p50 / p95 / p99 ve en uzun yanıt süresi. Hedef, gereksinim belgesindeki performans maddesidir (GAB 3.3.3):
listeleme ekranları 2 saniyenin altında, dashboard özet verileri 3 saniyenin altında. Karşılaştırma p95
üzerinden yapılır (isteklerin %95'i hedefin altında mı). Giriş isteği de 2 sn ile karşılaştırılır.

Locust yüzdelikleri yaklaşık değerlerdir: süreler kaydedilirken yuvarlanır (100 ms üstünde 10 ms'lik,
1 sn üstünde 100 ms'lik kovalar). Süreler istemcide ölçülür; yük üreten Locust ile sunucu aynı makinedeyse
ikisi işlemciyi paylaşır.
"""

import sys
from pathlib import Path

import pandas as pd

LIST_TARGET_MS = 2000
DASHBOARD_TARGET_MS = 3000


def target_ms(name: str) -> int:
    return DASHBOARD_TARGET_MS if name.startswith("dashboard") else LIST_TARGET_MS


def stats_path(arg: str) -> Path:
    path = Path(arg)
    return path if path.name.endswith("_stats.csv") else path.with_name(path.name + "_stats.csv")


def summarize(path: Path) -> pd.DataFrame:
    try:
        data = pd.read_csv(path, encoding="utf-8")
    except UnicodeDecodeError:  # Windows'ta PYTHONUTF8 olmadan çalıştırılmış Locust (sistem kod sayfası)
        data = pd.read_csv(path, encoding="cp1254")
    rows = []
    for values in data.to_dict("records"):
        name = values["Name"]
        aggregated = name == "Aggregated"
        count = int(values["Request Count"])
        failures = int(values["Failure Count"])
        p95 = float(values["95%"])
        target = None if aggregated else target_ms(name)
        rows.append(
            {
                "uc_nokta": "TOPLAM" if aggregated else f"{values['Type']} {name}",
                "istek": count,
                "hata_orani": round(failures / count, 4) if count else 0.0,
                "rps": round(float(values["Requests/s"]), 2),
                "p50_ms": float(values["50%"]),
                "p95_ms": p95,
                "p99_ms": float(values["99%"]),
                "max_ms": round(float(values["Max Response Time"]), 0),
                "hedef_ms": target if target else "",
                "p95_hedefte": ("evet" if p95 < target else "HAYIR") if target else "",
            }
        )
    return pd.DataFrame(rows)


def main(args: list[str]) -> None:
    if not args:
        raise SystemExit(__doc__)
    for arg in args:
        path = stats_path(arg)
        table = summarize(path)
        total = table[table["uc_nokta"] == "TOPLAM"].iloc[0]
        endpoints = table[table["uc_nokta"] != "TOPLAM"]
        missed = endpoints[endpoints["p95_hedefte"] == "HAYIR"]["uc_nokta"].tolist()
        print(f"\n=== {path.name}")
        print(table.to_string(index=False))
        print(
            f"Toplam: {int(total['istek'])} istek, {total['rps']} istek/sn, hata oranı {total['hata_orani']:.2%},"
            f" p50 {total['p50_ms']:.0f} ms, p95 {total['p95_ms']:.0f} ms."
        )
        if missed:
            print("p95 hedefini aşan uç noktalar: " + ", ".join(missed))
        else:
            print("Tüm uç noktalarda p95 hedefin altında (listeler 2 sn, dashboard 3 sn).")


if __name__ == "__main__":
    main(sys.argv[1:])
