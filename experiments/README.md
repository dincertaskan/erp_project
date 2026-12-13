# Deneyler

## Kurulum

```bash
cd experiments
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; PowerShell: .venv\Scripts\Activate.ps1; Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Aşağıdaki komutlar `experiments` klasöründe, sanal ortam etkinken çalıştırılır.

Deneyler Docker Compose ile çalışan sistem üzerinde yapılır. Ölçümden önce imajları güncelleyin (`docker compose up -d --build`) ve demo verisini yükleyin (README'deki seed adımı). Ölçümler veritabanına deney ürünleri ve siparişleri ekler; mümkünse ayrı bir veritabanında çalışın.

Yönetici şifresi `ERP_PASSWORD` ortam değişkeniyle verilir (bash: `ERP_PASSWORD=... komut`; PowerShell: önce `$env:ERP_PASSWORD='...'`, ardından komut). API adresi `--base-url` ya da `ERP_API` ile değiştirilebilir (varsayılan `http://localhost:8000`).

## Deney 1: Eşzamanlı onayda stok kilidi

Stratejiler backend'de `STOCK_STRATEGY` ile seçilir:

| Strateji | Davranış |
|---|---|
| `pessimistic` (varsayılan) | Ürün satırı `SELECT ... FOR UPDATE` ile kilitlenir |
| `optimistic` | Kilit yok; `UPDATE ... WHERE version = ?`, çakışmada 3 deneme, sonra 409 |
| `none` | Yalnızca deney referansı: kilitsiz oku-kontrol et-yaz (fazla satışa açık, üretimde kullanılmaz) |

İkinci ölçüm (v2: koşul başına 2 ısınma koşusu, rastgele koşul sırası, başarılı onay süresi ve verimi). Sonuçlar `results/deney1-v2.csv` dosyasına yazılır; ilk ölçümün `results/deney1.csv` dosyası korunur:

```bash
ERP_PASSWORD=... python deney1.py --strategies none,pessimistic,optimistic \
    --concurrency 10,50,100 --stock 0.5 --repetitions 30 --warmup 2 --seed 20261128 --workers 4 --restart \
    --database erp_deney1_v2 --pool-size 10 --max-overflow 12 --out results/deney1-v2.csv
python analyze_deney1.py results/deney1-v2.csv > results/deney1-v2-ozet.txt
```

PowerShell:

```powershell
$env:ERP_PASSWORD='...'
python deney1.py --strategies none,pessimistic,optimistic `
    --concurrency 10,50,100 --stock 0.5 --repetitions 30 --warmup 2 --seed 20261128 --workers 4 --restart `
    --database erp_deney1_v2 --pool-size 10 --max-overflow 12 --out results/deney1-v2.csv
python analyze_deney1.py results/deney1-v2.csv > results/deney1-v2-ozet.txt
```

İlk ölçüm (`results/deney1.csv`, 21.11.2026) ısınma ve rastgele sıra olmadan, `--database erp_deney` ile alınmıştı. Süre: yaklaşık 15 dakika (9 koşul × 32 koşu; strateji değiştikçe backend yeniden başlar).

- `--restart` backend'i strateji değiştikçe `STOCK_STRATEGY` ve `UVICORN_WORKERS` ile yeniden başlatır; bitince varsayılana (`pessimistic`, 1 worker, ana veritabanı) döndürür. Yalnızca backend konteyneri yeniden oluşturulur (`--no-deps`); db konteynerine dokunulmaz.
- Docker Compose komutları `--compose-dir` klasöründe (ya da `ERP_COMPOSE_DIR`) çalışır; varsayılan bu deponun köküdür. Betik bir git worktree'den çalıştırılıyorsa ana projenin klasörünü verin; yoksa Compose, worktree klasörünün adıyla ayrı bir proje kurmaya çalışır.
- API adresi `.env`'deki `BACKEND_PORT`'a göre verilir (ör. `--base-url http://127.0.0.1:8001`).
- `--database erp_deney1_v2` ayrı bir deney veritabanı kullanır: yoksa oluşturulur, backend açılışta göçleri uygular ve seed çalıştırılır; demo verisi kirlenmez. Yeni ad, ilk ölçümün veritabanında biriken deney kayıtlarıyla başlamamak içindir.
- `--pool-size 10 --max-overflow 12` worker başına bağlantı havuzudur; 4 worker × 22 = 88 bağlantı, PostgreSQL'in 100 bağlantı sınırının altında kalır.
- Her sipariş ayrı bir deney müşterisine aittir (`deney1-musteri-NNN@example.com`, yoksa oluşturulur). Onay müşteri istatistiklerini güncellerken müşteri satırını kilitlediğinden, tek müşteri kullanılsaydı onaylar bu kilitte sıraya girerdi.
- `--stock 0.5`, başlangıç stoğunu eşzamanlı istek sayısının yarısı yapar (talep stoktan fazla). Tam sayı da verilebilir.
- Koşullar (strateji × N, 9 koşul) `--seed` tohumuyla tamamen rastgele sıralanır; sıra başta yazdırılır ve her satırda `seed` ile `condition_order` sütunlarında saklanır. Tohum verilmezse üretilip kaydedilir.
- Her koşul `--warmup` (varsayılan 2) ısınma koşusuyla başlar. Isınma koşuları CSV'ye `warmup=1` olarak yazılır (`repetition` 1–2), ölçülen koşular `warmup=0` olarak (`repetition` 1–30); `analyze_deney1.py` ısınmaları çıkarır, medyanlarını yalnızca karşılaştırma için gösterir.
- Her koşu bir satır ekler: onaylanan, stok yetersiz, diğer hatalar, son stok, fazla satış (onaylanan − başlangıç stoğu), kayıp güncelleme (onaylanan satışların stoğa yansımayan kısmı), ortalama ve p95 süre, başarısız istek oranı. Ayrıca yalnızca başarılı onayların ortalama ve p95 süresi (`ok_mean_ms`, `ok_p95_ms`), koşu süresi (`duration_ms`: isteklerin gönderilmesinden son yanıta) ve saniyede başarılı onay (`ok_per_s` = onaylanan / koşu süresi). p95 doğrusal enterpolasyonlu yüzdeliktir.
- `analyze_deney1.py` strateji ve eşzamanlılık düzeyine göre medyan ve çeyrekler açıklığı (IQR) ile özet verir. Stratejiler arasındaki fark Kruskal-Wallis testi ve etki büyüklüğü ε² ile, ardından Holm düzeltmeli Dunn ikili karşılaştırmaları ve Cliff's δ ile incelenir; yeni CSV'de aynı testler `ok_p95_ms`, `ok_mean_ms` ve `ok_per_s` için de yapılır. Eski CSV (yeni sütunlar olmadan) eskisi gibi çözümlenir: `python analyze_deney1.py` (varsayılan `results/deney1.csv`).

Eşzamanlı onay istekleri Locust yerine `httpx` ile aynı anda gönderilir: her koşuda tam N isteğin birlikte başlaması ve koşunun sabit süre beklememesi için. Genel yük testi için Locust senaryosu ayrıca vardır.

## Deney 2: Sorgu indekslerinin etkisi

Anlamlı sonuç için önce Olist verisini yükleyin (ana README, "Olist verisi"). Araç backend konteynerinde çalışır; 0002 göçündeki indeksleri kaldırıp geri ekleyerek sorguları iki koşulda `EXPLAIN (ANALYZE, BUFFERS)` ile ölçer (ilk koşu ısınma, ardından N tekrar).

İki sorgu kümesi vardır (`--queries`):

| Küme | Ölçülen | Çıktı |
|---|---|---|
| `uc-nokta` (varsayılan) | 11 uç noktanın servis metodu çağrılır; ORM'in sürücüye gönderdiği SQL `before_cursor_execute` olayıyla yakalanır ve aynı metin, aynı parametrelerle ölçülür. Uç noktanın bütün sorguları (ör. liste, toplam sayı, durum sekmesi sayıları) ölçülür | `statement` sütunlu CSV; yakalanan SQL `--sql-out` dosyasına |
| `elle` | 21 ve 28.11.2026 ölçümlerindeki 9 sadeleştirilmiş SQL (eski sonuçları yeniden üretmek için) | eski biçimde CSV |

Uç noktalar: `GET /dashboard/summary`, `/dashboard/sales-trend?granularity=day`, `/dashboard/top-products?period=month&limit=5`, `/orders?page_size=20` (filtresiz, `status=pending` ve son 30 gün), `/customers/{id}/orders`, `/customers?sort=-total_spent`, `/reports/sales?group_by=product` (son 90 gün), `/products/{id}` ve `/products/{id}/movements`. Parametreler verideki son sipariş tarihine, en çok siparişi olan müşteriye ve en çok satan ürüne göre seçilir; dashboard servisine "şimdi" olarak son sipariş zamanı verilir. Ürün detayındaki "son 30 günde satılan" sorgusu servis içinde gerçek saati kullanır. Kimlik doğrulama sorgusu (kullanıcı kaydı) uç noktanın işi olmadığından ölçüme girmez.

Uç nokta sorgularıyla ölçüm (ana proje kökünde; Git Bash'te önce `export MSYS_NO_PATHCONV=1`; veritabanı aşağıdaki 28.11.2026 komutlarıyla kurulmuş `erp_deney2`):

```bash
docker compose run --rm --no-deps -T -v "$(pwd)/backend:/app" -v "$(pwd)/experiments/results:/results" -w /app \
  -e DATABASE_URL=postgresql+psycopg://erp:erp@db:5432/erp_deney2 \
  backend python -m app.benchmarks.indexes --repetitions 30 --sql-out /results/deney2-sorgular.sql \
  > experiments/results/deney2-v2.csv
cd experiments && python analyze_deney2.py results/deney2-v2.csv > results/deney2-v2-ozet.txt
```

Süre: birkaç dakika (31 sorgu × 31 koşu × 2 koşul).

- `results/deney2-sorgular.sql`, ölçülen SQL'i parametreleri yerine konmuş olarak uç nokta başına listeler (ölçümde parametreler, uygulamadaki gibi, sürücüye ayrı gönderilir).
- `analyze_deney2.py`, `statement` sütunu olan CSV'de her tekrarda uç noktanın sorgularının sürelerini toplar ve uç nokta başına test eder (isteğin veritabanında geçirdiği süre); ardından sorgu bazında medyanları listeler. Eski CSV'ler sorgu başına çözümlenir.
- İndeksler göç geri alınarak değil doğrudan kaldırılır (`alembic downgrade 0001` sipariş kodu dizisini de geri alırdı) ve araç bitince, hata olsa bile, geri eklenir.
- `analyze_deney2.py` medyan süreleri ve hızlanma oranını (medyanlar oranı, bootstrap ile %95 güven aralığı) verir. İki koşul çift yönlü Mann-Whitney U testi ve Cliff's δ ile karşılaştırılır; p değerlerine (sorgu ya da uç nokta sayısı kadar) Holm düzeltmesi uygulanır.
- Ölçüm sırasında başka yük çalıştırmayın (Deney 1, testler ya da Locust ile aynı anda değil).
- Ölçümü demo veritabanında değil, yalnızca seed ve Olist verisi içeren ayrı bir veritabanında yapın. Tarih aralıkları verideki son sipariş tarihine göre seçildiği için yakın tarihli birkaç kayıt bile (ör. deney pilotu siparişleri) aralıkları boşaltır ve sonucu bozar.

### HTTP yanıt süreleri (isteğe bağlı)

`deney2_http.py` aynı uç noktaları aynı parametrelerle HTTP üzerinden sırayla çağırır (uç nokta başına 3 ısınma + N istek) ve uçtan uca süreyi (ağ, kimlik doğrulama, uygulama, serileştirme) indeksli ve indekssiz koşulda ölçer. Backend'i `--database` veritabanına bağlayıp yeniden başlatır (db konteynerine dokunmaz), indeksleri ölçüm aracının `--only drop|create` komutuyla kaldırıp geri ekler ve bitince ikisini de varsayılana döndürür:

```bash
ERP_PASSWORD=... python deney2_http.py --database erp_deney2 --repetitions 30 --out results/deney2-http.csv \
    > results/deney2-http-ozet.txt
python deney2_http.py --summary results/deney2-http.csv   # yalnızca özet
```

Worktree'den çalıştırırken `--compose-dir` ana proje klasörü olmalıdır (`--backend-dir` varsayılan olarak bu deponun `backend` klasörüdür). Süre: 1–2 dakika.

### 28.11.2026 ölçümü (elle yazılmış sorgular)

```bash
docker compose exec -T db createdb -U erp erp_deney2
docker compose run --rm --no-deps -T -v "$(pwd)/backend:/app" -w /app   -e DATABASE_URL=postgresql+psycopg://erp:erp@db:5432/erp_deney2 -e SEED_PASSWORD="$ERP_PASSWORD"   backend sh -c "alembic upgrade head && python -m app.seed && python -m app.olist --data-dir data/olist"
docker compose run --rm --no-deps -T -v "$(pwd)/backend:/app" -w /app   -e DATABASE_URL=postgresql+psycopg://erp:erp@db:5432/erp_deney2   backend python -m app.benchmarks.indexes --queries elle --repetitions 30 > experiments/results/deney2.csv
```

## Deney 3: SUS

Materyaller ve puanlama `sus/` klasöründe (bkz. `sus/README.md`).

## Birliktelik analizi: Birlikte alınan ürünler (birliktelik kuralları)

"Bunu alanlar bunları da aldı" önerisinin (PBI-55) veriyle ne kadar beslenebildiğini ölçer: birden çok ürünlü sipariş oranı, her "en az birlikte sipariş" eşiğinde ürün ve kategori kuralı sayısı, kapsama (en az bir kuralı olan ürün oranı) ve örneklenen ürünlerde önerilerin kaynağı (`birlikte_alinan` / `kategori`). Betik backend ortamında çalışır ve yalnızca okur; kuralların önce `python -m app.associations` ile yazılmış olması gerekir. Demo verisini bozmamak için `erp_deney2`'nin kopyasında çalışın (ana proje kökünde, Git Bash):

```bash
docker compose exec -T db createdb -U erp -T erp_deney2 erp_assoc
cd backend
export DATABASE_URL=postgresql+psycopg://erp:erp@127.0.0.1:5434/erp_assoc PYTHONUTF8=1
alembic upgrade head && python -m app.associations
python ../experiments/birliktelik_analizi.py --sample 1000 > ../experiments/results/birliktelik-ozet.txt
cd .. && docker compose exec -T db dropdb -U erp erp_assoc
```

Sonuçlar ve eşik kararları: `results/README.md`, "Birliktelik analizi".

## Genel yük testi (Locust)

Yönetici (dashboard, sipariş, ürün ve müşteri listeleri) ve depo personeli (stok listesi, stok özeti, kritik stok) kullanıcıları; her kullanıcı istekler arasında 1–3 sn bekler. `yuk_testi.py` senaryoyu sırayla 50 ve 100 sanal kullanıcıyla 5'er dakika çalıştırır (saniyede 10 kullanıcı başlatılır, koşular arasında 30 sn ara) ve Locust CSV'lerini `results/yuk-50_*.csv`, `results/yuk-100_*.csv` olarak yazar; ardından `analyze_yuk.py` özeti verir.

Gereksinim belgesindeki performans hedefleri (GAB 3.3.3): listeleme ekranları yaklaşık 100.000 sipariş varken 2 saniyenin altında açılmalı, dashboard özet verileri 3 saniyenin altında yüklenmeli, sistem en az 20 eşzamanlı kullanıcıyı belirgin yavaşlama olmadan desteklemeli. Bu yüzden ölçüm Olist verili veritabanında yapılır. Backend'i ölçüm boyunca `erp_deney2`'ye bağlayın, bitince geri alın (ana proje kökünde; yalnızca backend yeniden başlar):

```bash
POSTGRES_DB=erp_deney2 UVICORN_WORKERS=4 docker compose up -d --no-deps backend
cd experiments
ERP_PASSWORD=... python yuk_testi.py --host http://localhost:8000 --users 50,100 --duration 5m > results/yuk-ozet.txt
cd .. && docker compose up -d --no-deps backend   # varsayılana dön
```

PowerShell:

```powershell
$env:POSTGRES_DB='erp_deney2'; $env:UVICORN_WORKERS='4'; docker compose up -d --no-deps backend
Remove-Item Env:POSTGRES_DB, Env:UVICORN_WORKERS
cd experiments
$env:ERP_PASSWORD='...'
python yuk_testi.py --host http://localhost:8000 --users 50,100 --duration 5m > results/yuk-ozet.txt
cd ..; docker compose up -d --no-deps backend
```

- Süre: yaklaşık 11 dakika. Sonradan yalnızca özet: `python analyze_yuk.py results/yuk-50 results/yuk-100`.
- `analyze_yuk.py` her uç nokta ve toplam için istek sayısı, başarısız istek oranı, saniyedeki istek (RPS), p50 / p95 / p99 ve en uzun süreyi verir; p95'i hedefle karşılaştırır (dashboard uç noktaları 3 sn, diğerleri 2 sn).
- Locust yüzdelikleri yuvarlanmış kovalardan hesaplanır (yaklaşık değer). Yük üreten Locust ile sunucu aynı makinede çalışır.
- İstek adlarında Türkçe karakter olduğu için `yuk_testi.py` Locust'u `PYTHONUTF8=1` ile çalıştırır; Locust doğrudan çalıştırıldıysa `analyze_yuk.py` Windows kod sayfasıyla yazılmış CSV'yi de okur.

## Ortam bilgisi

Sonuçları raporlarken işlemci, bellek, işletim sistemi, Docker sürümü, worker sayısı ve veri hacmini (Olist yüklü mü) not edin.
